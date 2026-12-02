
from app.database.connection import get_supabase_client


def create_video(
    user_id: str,
    video_data: dict
) -> dict:
    """
    Create a video record for an authenticated user.
    New videos start with pending status.
    """

    client = get_supabase_client()

    payload = {
        "user_id": user_id,
        "youtube_video_id": video_data["video_id"],
        "youtube_url": video_data["youtube_url"],
        "title": video_data.get("title"),
        "language": video_data.get("language"),
        "language_code": video_data.get("language_code"),
        "is_generated": video_data.get("is_generated"),
        "status": "pending"
    }

    response = (
        client.table("videos")
        .insert(payload)
        .execute()
    )

    return response.data[0]


def update_video_status(
    video_id: str,
    status: str,
    error_message: str | None = None
) -> dict:
    """
    Update video ingestion status.
    """

    allowed_statuses = {
        "pending",
        "extracting",
        "chunking",
        "embedding",
        "ready",
        "failed"
    }

    if status not in allowed_statuses:
        raise ValueError(f"Invalid video status: {status}")

    client = get_supabase_client()

    payload = {
        "status": status,
        "error_message": error_message
    }

    response = (
        client.table("videos")
        .update(payload)
        .eq("id", video_id)
        .execute()
    )

    if not response.data:
        raise ValueError("Video status update failed.")

    return response.data[0]


def insert_transcript_chunks(
    video_id: str,
    chunks: list[dict],
    embeddings
) -> int:
    """
    Store transcript chunks and their E5 embeddings.

    Embeddings must have shape:
    (number_of_chunks, 384)
    """

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match."
        )

    if not chunks:
        return 0

    client = get_supabase_client()

    batch_size = 50
    inserted_count = 0

    for start in range(0, len(chunks), batch_size):

        batch_chunks = chunks[start:start + batch_size]
        batch_embeddings = embeddings[start:start + batch_size]

        records = []

        for chunk, embedding in zip(
            batch_chunks,
            batch_embeddings
        ):

            vector = embedding.tolist()

            if len(vector) != 384:
                raise ValueError(
                    "Embedding must contain exactly 384 dimensions."
                )

            records.append({
                "video_id": video_id,
                "chunk_index": chunk["chunk_index"],
                "content": chunk["text"],
                "start_time": chunk["start_time"],
                "end_time": chunk["end_time"],
                "language_code": chunk["language_code"],
                "token_count": chunk["token_count"],
                "model_input_tokens": chunk["model_input_tokens"],
                "segment_count": chunk["segment_count"],
                "embedding": vector
            })

        response = (
            client.table("transcript_chunks")
            .insert(records)
            .execute()
        )

        inserted_count += len(response.data)

    return inserted_count


def get_video_by_id(video_id: str) -> dict | None:
    """Retrieve a video record by its database UUID."""

    client = get_supabase_client()

    response = (
        client.table("videos")
        .select("*")
        .eq("id", video_id)
        .limit(1)
        .execute()
    )

    return response.data[0] if response.data else None


def get_video_chunks(video_id: str) -> list[dict]:
    """Retrieve all transcript chunks belonging to a video."""

    client = get_supabase_client()

    response = (
        client.table("transcript_chunks")
        .select(
            "id, chunk_index, content, start_time, "
            "end_time, language_code"
        )
        .eq("video_id", video_id)
        .order("chunk_index")
        .execute()
    )

    return response.data



def delete_transcript_chunks(video_id: str) -> int:
    """
    Delete existing chunks for a video before re-ingestion.

    This prevents duplicate chunk_index conflicts when retrying
    a previously failed ingestion.
    """

    client = get_supabase_client()

    response = (
        client.table("transcript_chunks")
        .delete()
        .eq("video_id", video_id)
        .execute()
    )

    return len(response.data or [])
