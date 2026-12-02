
from app.database.connection import get_supabase_client

from app.database.repository import (
    create_video,
    insert_transcript_chunks,
    get_video_by_id,
    get_video_chunks,
)

from app.database.repository import update_video_status

from app.services.transcript_service import get_video_transcript
from app.services.chunking_service import chunk_transcript
from app.services.embedding_service import embed_passages


# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

USER_ID = "2b87e26c-2dc2-43a9-a078-a83ba5a44688"

YOUTUBE_URL = "https://www.youtube.com/watch?v=BgeNDG5jD60"

client = get_supabase_client()
created_video_id = None


try:
    print("\n1. Checking for an existing test video...")

    existing = (
        client.table("videos")
        .select("id")
        .eq("user_id", USER_ID)
        .eq("youtube_video_id", "BgeNDG5jD60")
        .limit(1)
        .execute()
    )

    if existing.data:
        raise RuntimeError(
            "A video with this YouTube ID already exists "
            "for this user. No new record was created. "
            "Use a different test video or inspect the existing record."
        )

    print("No duplicate found.")

    # -----------------------------------------
    # 2. EXTRACT TRANSCRIPT
    # -----------------------------------------

    print("\n2. Extracting YouTube transcript...")

    transcript_data = get_video_transcript(YOUTUBE_URL)

    print("Transcript extracted successfully.")
    print("Language:", transcript_data["language"])
    print("Segments:", transcript_data["total_segments"])

    # -----------------------------------------
    # 3. CREATE CHUNKS
    # -----------------------------------------

    print("\n3. Creating transcript chunks...")

    chunks = chunk_transcript(
        segments=transcript_data["transcript"],
        video_id=transcript_data["video_id"],
        language_code=transcript_data["language_code"],
        chunk_size=400,
        chunk_overlap=60
    )

    if len(chunks) < 3:
        raise RuntimeError(
            "Transcript produced fewer than 3 chunks."
        )

    test_chunks = chunks[:3]

    print("Total chunks generated:", len(chunks))
    print("Chunks selected for test:", len(test_chunks))

    # -----------------------------------------
    # 4. GENERATE EMBEDDINGS
    # -----------------------------------------

    print("\n4. Generating E5 embeddings...")

    embeddings = embed_passages(test_chunks)

    print("Embedding shape:", embeddings.shape)

    if embeddings.shape != (3, 384):
        raise RuntimeError(
            f"Unexpected embedding shape: {embeddings.shape}"
        )

    # -----------------------------------------
    # 5. CREATE VIDEO RECORD
    # -----------------------------------------

    print("\n5. Creating video record in Supabase...")

    video_record = create_video(
        user_id=USER_ID,
        video_data={
            "video_id": transcript_data["video_id"],
            "youtube_url": YOUTUBE_URL,
            "title": "Supabase Storage Test",
            "language": transcript_data["language"],
            "language_code": transcript_data["language_code"],
            "is_generated": transcript_data["is_generated"],
        }
    )

    created_video_id = video_record["id"]

    print("Video record created.")
    print("Database video UUID:", created_video_id)
    print("Initial status:", video_record["status"])

    # -----------------------------------------
    # 6. INSERT TRANSCRIPT CHUNKS
    # -----------------------------------------

    print("\n6. Inserting chunks and embeddings...")

    inserted_count = insert_transcript_chunks(
        video_id=created_video_id,
        chunks=test_chunks,
        embeddings=embeddings
    )

    print("Inserted chunks:", inserted_count)

    if inserted_count != 3:
        raise RuntimeError(
            f"Expected 3 inserted chunks, got {inserted_count}"
        )

    # -----------------------------------------
    # 7. VERIFY DATABASE RECORDS
    # -----------------------------------------

    print("\n7. Verifying stored records...")

    stored_video = get_video_by_id(created_video_id)
    stored_chunks = get_video_chunks(created_video_id)

    print("Stored video status:", stored_video["status"])
    print("Retrieved chunk count:", len(stored_chunks))

    assert stored_video["user_id"] == USER_ID
    assert stored_video["status"] == "pending"
    assert len(stored_chunks) == 3

    print("\nSUCCESS: Supabase storage test passed!")

finally:
    # -----------------------------------------
    # 8. CLEAN UP TEMPORARY TEST DATA
    # -----------------------------------------

    if created_video_id:
        print("\nCleaning up temporary test data...")

        client.table("videos").delete().eq(
            "id", created_video_id
        ).eq(
            "user_id", USER_ID
        ).execute()

        print("Temporary video and its chunks deleted.")
