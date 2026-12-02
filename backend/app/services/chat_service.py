
import re

from app.database.connection import get_supabase_client
from app.services.conversation_service import get_conversation, add_message
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.context_service import (
    assemble_context,
    expand_context_chunks,
)
from app.services.llm_service import generate_answer


def process_chat_message(
    conversation_id: str,
    user_id: str,
    question: str,
) -> dict:
    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    # 1. Verify conversation ownership.
    conversation = get_conversation(
        conversation_id=conversation_id,
        user_id=user_id,
    )

    if not conversation:
        raise ValueError("Conversation not found or expired.")

    # 2. Verify ownership and readiness of the associated video.
    client = get_supabase_client()

    video_response = (
        client.table("videos")
        .select("id, youtube_video_id, status")
        .eq("id", conversation["video_id"])
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )

    if not video_response.data:
        raise ValueError("Video not found.")

    video = video_response.data[0]

    if video["status"] != "ready":
        raise ValueError("Video transcript is not ready yet.")

    # 3. Hybrid retrieval + reranking.
    chunks = retrieve_relevant_chunks(
        query=question,
        video_id=video["id"],
        top_k=8,
        vector_k=30,
        keyword_k=30,
        candidate_k=30,
    )

    if not chunks:
        raise ValueError(
            "No relevant transcript passages were found for this question."
        )

    # 4. Expand the selected chunks with neighbouring discussion.
    expanded_chunks = expand_context_chunks(
        chunks=chunks,
        video_id=video["id"],
        window=1,
        max_chunks=20,
    )

    # Safeguard: use retrieved chunks if expansion returns nothing.
    if not expanded_chunks:
        expanded_chunks = chunks

    # 5. Assemble context using the actual YouTube video ID.
    context_data = assemble_context(
        chunks=expanded_chunks,
        youtube_video_id=video["youtube_video_id"],
        max_context_chars=18000,
    )

    context = context_data["context"]
    sources = context_data["sources"]

    if not context.strip() or not sources:
        raise ValueError("Could not build transcript context.")

    # 6. Generate an answer in the conversation's saved language.
    result = generate_answer(
        question=question,
        context=context,
        response_language=conversation.get(
            "response_language", "English"
        ),
        max_completion_tokens=1800,
    )

    answer = result["answer"]
    model = result["model"]
    token_usage = result.get("usage")

    # 7. Validate citations against the supplied source IDs.
    valid_source_ids = {
        source["source_id"] for source in sources
    }

    cited_ids = set(re.findall(r"\[(S\d+)\]", answer))
    invalid_ids = cited_ids - valid_source_ids

    for invalid_id in invalid_ids:
        answer = answer.replace(f"[{invalid_id}]", "")

    # Return only sources actually cited by the LLM.
    selected_sources = [
        source
        for source in sources
        if source["source_id"] in cited_ids
    ]

    # 8. Save the user message.
    user_message = add_message(
        conversation_id=conversation_id,
        role="user",
        content=question,
    )

    # 9. Save the assistant response and its cited source metadata.
    assistant_message = add_message(
        conversation_id=conversation_id,
        role="assistant",
        content=answer,
        sources=selected_sources,
        token_usage=token_usage,
    )

    return {
        "conversation_id": conversation_id,
        "user_message": user_message,
        "assistant_message": assistant_message,
        "answer": answer,
        "sources": selected_sources,
        "token_usage": token_usage,
        "model": model,
    }
