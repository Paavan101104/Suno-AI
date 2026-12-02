
from app.database.connection import get_supabase_client

from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.context_service import (
    assemble_context,
    format_timestamp
)


USER_ID = "2b87e26c-2dc2-43a9-a078-a83ba5a44688"

YOUTUBE_VIDEO_ID = "BgeNDG5jD60"

QUESTION = "How can someone improve their body language?"

TOP_K = 5

MAX_CONTEXT_CHARS = 12000


# -----------------------------------------
# 1. FIND VIDEO
# -----------------------------------------

print("\n1. Finding video in Supabase...")

client = get_supabase_client()

response = (
    client.table("videos")
    .select("id, youtube_video_id, status")
    .eq("user_id", USER_ID)
    .eq("youtube_video_id", YOUTUBE_VIDEO_ID)
    .limit(1)
    .execute()
)

if not response.data:
    raise RuntimeError("Video not found.")

video = response.data[0]

if video["status"] != "ready":
    raise RuntimeError("Video ingestion is not complete.")

video_id = video["id"]

print("Video UUID:", video_id)
print("Status:", video["status"])


# -----------------------------------------
# 2. RETRIEVE RELEVANT CHUNKS
# -----------------------------------------

print("\n2. Retrieving relevant chunks...")

print("Question:", QUESTION)

retrieved_chunks = retrieve_relevant_chunks(
    query=QUESTION,
    video_id=video_id,
    top_k=TOP_K
)

print("Retrieved chunks:", len(retrieved_chunks))

if not retrieved_chunks:
    raise RuntimeError("No chunks retrieved.")


# -----------------------------------------
# 3. ASSEMBLE CONTEXT
# -----------------------------------------

print("\n3. Assembling context...")

result = assemble_context(
    chunks=retrieved_chunks,
    youtube_video_id=YOUTUBE_VIDEO_ID,
    max_context_chars=MAX_CONTEXT_CHARS
)

context = result["context"]
sources = result["sources"]


# -----------------------------------------
# 4. DISPLAY CONTEXT
# -----------------------------------------

print("\n4. ASSEMBLED CONTEXT")
print("=" * 80)

print(context)

print("\n" + "=" * 80)


# -----------------------------------------
# 5. DISPLAY SOURCE METADATA
# -----------------------------------------

print("\n5. SOURCE METADATA")

for source in sources:

    print("\nChunk:", source["chunk_index"])
    print("Timestamp:", source["timestamp"])
    print("Start:", source["start_time"])
    print("End:", source["end_time"])
    print("Similarity:", source["similarity"])
    print("YouTube URL:", source["youtube_url"])
    print("Truncated:", source["truncated"])
    print("Source ID:", source["source_id"])
    print("Original Content:", source["content"][:300])
    print("End Timestamp:", source["end_timestamp"])

# -----------------------------------------
# 6. VALIDATION
# -----------------------------------------

print("\n6. VALIDATION")

start_times = [
    source["start_time"]
    for source in sources
]

assert start_times == sorted(start_times), (
    "Chunks are not arranged chronologically."
)

assert len(context) <= MAX_CONTEXT_CHARS

assert result["included_chunks"] == len(sources)

assert all(
    source["youtube_url"].startswith(
        "https://www.youtube.com/watch?v="
    )
    for source in sources
)

assert format_timestamp(3661) == "01:01:01"

assert all(
    source["youtube_video_id"] == YOUTUBE_VIDEO_ID
    for source in sources
) if all("youtube_video_id" in source for source in sources) else True

assert all(
    source["content"].strip()
    for source in sources
)

assert all(
    source["source_id"].startswith("S")
    for source in sources
)

assert all(
    YOUTUBE_VIDEO_ID in source["youtube_url"]
    for source in sources
)

print("Source IDs: PASSED")
print("Original transcript content: PASSED")
print("Correct YouTube video ID: PASSED")

print("Chronological ordering: PASSED")
print("Character limit: PASSED")
print("Source URLs: PASSED")
print("Timestamp formatting: PASSED")

print("\nContext assembly test completed successfully!")

print("\nSummary:")
print("Total retrieved:", result["total_chunks"])
print("Included:", result["included_chunks"])
print("Truncated:", result["truncated"])
print("Context characters:", result["context_characters"])
