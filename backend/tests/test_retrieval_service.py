
from app.database.connection import get_supabase_client
from app.services.retrieval_service import retrieve_relevant_chunks


# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

USER_ID = "2b87e26c-2dc2-43a9-a078-a83ba5a44688"

YOUTUBE_VIDEO_ID = "BgeNDG5jD60"

QUESTIONS = [
    "What is this video mainly about?",
    "What are the four communication skills?",
    "How can someone improve their body language?",
    "What does the speaker say about self-awareness?",
    "रिश्तों में बेहतर बातचीत करने के लिए क्या करना चाहिए?",
    "What is the 30-day plan discussed in the video?"
]


# -----------------------------------------
# 1. FIND VIDEO IN SUPABASE
# -----------------------------------------

print("\n1. Finding video in Supabase...")

client = get_supabase_client()

response = (
    client.table("videos")
    .select("id, youtube_video_id, title, status")
    .eq("user_id", USER_ID)
    .eq("youtube_video_id", YOUTUBE_VIDEO_ID)
    .limit(1)
    .execute()
)

if not response.data:
    raise RuntimeError(
        "Video not found. Insert a video and its transcript chunks first."
    )

video = response.data[0]

print("Video found!")
print("Database UUID:", video["id"])
print("Status:", video["status"])


# -----------------------------------------
# 2. CHECK STORED CHUNKS
# -----------------------------------------

print("\n2. Checking stored transcript chunks...")

chunk_response = (
    client.table("transcript_chunks")
    .select("id")
    .eq("video_id", video["id"])
    .execute()
)

print("Stored chunks:", len(chunk_response.data))

if not chunk_response.data:
    raise RuntimeError("No transcript chunks found for this video.")


# -----------------------------------------
# 3. RETRIEVE RELEVANT CHUNKS
# -----------------------------------------

print("\n3. Running vector similarity search...")

for question in QUESTIONS:

    print("\n" + "=" * 80)
    print("QUESTION:", question)
    print("=" * 80)

    results = retrieve_relevant_chunks(
        query=question,
        video_id=video["id"],
        top_k=5
    )

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print("Chunk:", result["chunk_index"])
        print("Similarity:", round(result["similarity"], 4))
        print("Timestamp:", result["start_time"], "-", result["end_time"])
        print("Content:", result["content"][:700])



# -----------------------------------------
# 4. DISPLAY RESULTS
# -----------------------------------------

print("\n4. Retrieval Results")
print("=" * 70)

if not results:
    print("No matching chunks returned.")

for index, result in enumerate(results, start=1):

    print(f"\nResult {index}")
    print("-" * 70)

    print("Chunk index:", result["chunk_index"])
    print("Start time:", result["start_time"])
    print("End time:", result["end_time"])
    print("Similarity:", round(result["similarity"], 4))

    print("\nContent:")
    print(result["content"])

print("\n" + "=" * 70)

print("Retrieval test completed.")
