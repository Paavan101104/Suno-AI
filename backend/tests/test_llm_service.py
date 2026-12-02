
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.context_service import assemble_context
from app.services.llm_service import generate_answer


# Existing persistent video in Supabase
VIDEO_ID = "9c23537e-36da-49d9-9ca5-1fdc74ecf709"

question = "What is the 30-day plan discussed in the video?"
response_language = "English"

print("\n1. Retrieving relevant transcript chunks...")

chunks = retrieve_relevant_chunks(
    query=question,
    video_id=VIDEO_ID,
    top_k=5
)

print(f"Retrieved chunks: {len(chunks)}")

if not chunks:
    raise RuntimeError("No relevant transcript chunks found.")

print("\n2. Assembling transcript context...")

context_data = assemble_context(
    chunks=chunks,
    video_id=VIDEO_ID,
    max_context_chars=12000
)

context = context_data["context"]

print(f"Context characters: {len(context)}")
print(f"Included chunks: {context_data['included_chunks']}")

print("\n3. Generating answer using Groq...")

result = generate_answer(
    question=question,
    context=context,
    response_language=response_language
)

print("\n" + "=" * 60)
print("SUNOAI GENERATED ANSWER")
print("=" * 60)

print(result["answer"])

print("\n" + "=" * 60)
print("MODEL INFORMATION")
print("=" * 60)

print("Model:", result["model"])
print("Token Usage:", result["usage"])

print("\nRAG TEST COMPLETED")
