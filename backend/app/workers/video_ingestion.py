
from app.database.repository import (
    update_video_status,
    insert_transcript_chunks,
    delete_transcript_chunks
)

from app.services.transcript_service import (
    get_video_transcript
)

from app.services.transcript_cleaner import (
    clean_transcript_segments
)

from app.services.chunking_service import chunk_transcript

from app.services.embedding_service import embed_passages


def process_video_ingestion(
    video_id: str,
    youtube_url: str,
    language_code: str | None = None
) -> dict:
    """
    Execute the complete video ingestion pipeline.

    video_id: Supabase video UUID.
    youtube_url: Original YouTube URL.
    """

    try:
        # 1. Extract transcript
        update_video_status(video_id, "extracting")

        transcript_data = get_video_transcript(
            youtube_url=youtube_url,
            language_code=language_code
        )

        segments = transcript_data["transcript"]

        if not segments:
            raise ValueError("No transcript segments available.")

        # 2. Clean transcript
        cleaned_segments = clean_transcript_segments(segments)

        if not cleaned_segments:
            raise ValueError("Transcript is empty after cleaning.")

        # 3. Generate chunks
        update_video_status(video_id, "chunking")

        chunks = chunk_transcript(
            segments=cleaned_segments,
            video_id=transcript_data["video_id"],
            language_code=transcript_data["language_code"],
            chunk_size=400,
            chunk_overlap=60
        )

        if not chunks:
            raise ValueError("No transcript chunks were generated.")

        # 4. Generate embeddings
        update_video_status(video_id, "embedding")

        embeddings = embed_passages(chunks)

        # 5. Persist transcript metadata
        from app.database.connection import get_supabase_client

        client = get_supabase_client()

        client.table("videos").update({
            "language": transcript_data["language"],
            "language_code": transcript_data["language_code"],
            "is_generated": transcript_data["is_generated"]
        }).eq("id", video_id).execute()
        # 6. Remove any partial chunks from an earlier failed attempt.
        delete_transcript_chunks(video_id)
        # 6. Store chunks
        inserted_count = insert_transcript_chunks(
            video_id=video_id,
            chunks=chunks,
            embeddings=embeddings
        )

        if inserted_count != len(chunks):
            raise RuntimeError(
                "Not all transcript chunks were stored."
            )

        # 7. Mark ingestion complete
        update_video_status(video_id, "ready")

        return {
            "video_id": video_id,
            "youtube_video_id": transcript_data["video_id"],
            "status": "ready",
            "total_segments": len(cleaned_segments),
            "total_chunks": len(chunks),
            "inserted_chunks": inserted_count,
            "language": transcript_data["language"],
            "language_code": transcript_data["language_code"]
        }

    except Exception as error:

        try:
            update_video_status(
                video_id=video_id,
                status="failed",
                error_message=str(error)[:1000]
            )
        except Exception:
            pass

        raise
