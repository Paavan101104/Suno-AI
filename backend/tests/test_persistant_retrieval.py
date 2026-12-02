
from app.database.connection import get_supabase_client

from app.database.repository import (
    create_video,
    insert_transcript_chunks,
    update_video_status,
)

from app.services.transcript_service import get_video_transcript
from app.services.chunking_service import chunk_transcript
from app.services.embedding_service import embed_passages


USER_ID = "2b87e26c-2dc2-43a9-a078-a83ba5a44688"

YOUTUBE_URL = "https://www.youtube.com/watch?v=BgeNDG5jD60"

YOUTUBE_VIDEO_ID = "BgeNDG5jD60"


def main():

    client = get_supabase_client()

    video_id = None

    print("\n1. Checking for existing video...")

    existing = (
        client.table("videos")
        .select("id, status")
        .eq("user_id", USER_ID)
        .eq("youtube_video_id", YOUTUBE_VIDEO_ID)
        .limit(1)
        .execute()
    )

    if existing.data:
        print("This video already exists in Supabase.")
        print("Video UUID:", existing.data[0]["id"])
        print("Status:", existing.data[0]["status"])
        print("Stopping to avoid duplicate insertion.")
        return

    try:

        # ---------------------------------
        # 2. EXTRACT TRANSCRIPT
        # ---------------------------------

        print("\n2. Extracting transcript...")

        transcript_data = get_video_transcript(YOUTUBE_URL)

        print("Transcript language:", transcript_data["language"])
        print("Total segments:", transcript_data["total_segments"])

        # ---------------------------------
        # 3. CREATE CHUNKS
        # ---------------------------------

        print("\n3. Creating chunks...")

        chunks = chunk_transcript(
            segments=transcript_data["transcript"],
            video_id=transcript_data["video_id"],
            language_code=transcript_data["language_code"],
            chunk_size=400,
            chunk_overlap=60
        )

        print("Total chunks:", len(chunks))

        if not chunks:
            raise RuntimeError("No transcript chunks generated.")

        # ---------------------------------
        # 4. CREATE VIDEO RECORD
        # ---------------------------------

        print("\n4. Creating pending video record...")

        video_record = create_video(
            user_id=USER_ID,
            video_data={
                "video_id": transcript_data["video_id"],
                "youtube_url": YOUTUBE_URL,
                "title": "SunoAI Persistent Retrieval Test",
                "language": transcript_data["language"],
                "language_code": transcript_data["language_code"],
                "is_generated": transcript_data["is_generated"],
            }
        )

        video_id = video_record["id"]

        print("Video UUID:", video_id)
        print("Status:", video_record["status"])

        # ---------------------------------
        # 5. GENERATE EMBEDDINGS
        # ---------------------------------

        update_video_status(video_id, "embedding")

        print("\n5. Generating embeddings...")

        embeddings = embed_passages(chunks)

        print("Embedding shape:", embeddings.shape)

        if embeddings.shape != (len(chunks), 384):
            raise RuntimeError("Unexpected embedding dimensions.")

        # ---------------------------------
        # 6. STORE ALL CHUNKS
        # ---------------------------------

        print("\n6. Inserting all transcript chunks...")

        inserted_count = insert_transcript_chunks(
            video_id=video_id,
            chunks=chunks,
            embeddings=embeddings
        )

        print("Inserted chunks:", inserted_count)

        if inserted_count != len(chunks):
            raise RuntimeError("Not all chunks were inserted.")

        # ---------------------------------
        # 7. VERIFY STORAGE
        # ---------------------------------

        print("\n7. Verifying stored chunks...")

        stored = (
            client.table("transcript_chunks")
            .select("id")
            .eq("video_id", video_id)
            .execute()
        )

        stored_count = len(stored.data)

        print("Database chunk count:", stored_count)

        if stored_count != len(chunks):
            raise RuntimeError("Database chunk count mismatch.")

        # ---------------------------------
        # 8. MARK VIDEO READY
        # ---------------------------------

        update_video_status(video_id, "ready")

        print("\nSUCCESS: Persistent ingestion completed!")
        print("Video UUID:", video_id)
        print("Final status: ready")
        print("Total stored chunks:", stored_count)

        print("\nThis dataset will remain in Supabase.")

    except Exception as error:

        print("\nINGESTION FAILED:", str(error))

        if video_id:
            try:
                update_video_status(
                    video_id,
                    "failed",
                    str(error)[:1000]
                )
                print("Video status updated to failed.")
            except Exception as status_error:
                print("Could not update failure status:", status_error)

        raise


if __name__ == "__main__":
    main()
