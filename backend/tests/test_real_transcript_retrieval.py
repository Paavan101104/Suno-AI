
import numpy as np

from app.services.transcript_service import get_video_transcript
from app.services.chunking_service import chunk_transcript
from app.services.embedding_service import (
    embed_passages,
    embed_query
)


VIDEOS = [
    {
        "name": "English Video",
        "url": "https://www.youtube.com/watch?v=BgeNDG5jD60",
        "language_code": "en"
    },
    {
        "name": "Hindi Video",
        "url": "https://www.youtube.com/watch?v=yNbyUd2alyA",
        "language_code": "hi"
    }
]


def process_video(video):

    print("\n" + "=" * 65)
    print("PROCESSING:", video["name"])
    print("=" * 65)

    # 1. Extract transcript
    result = get_video_transcript(
        youtube_url=video["url"],
        language_code=video["language_code"]
    )

    segments = result["transcript"]

    print("Video ID:", result["video_id"])
    print("Language:", result["language"])
    print("Language code:", result["language_code"])
    print("Auto-generated:", result["is_generated"])
    print("Total transcript segments:", result["total_segments"])

    # 2. Create chunks
    chunks = chunk_transcript(
        segments=segments,
        video_id=result["video_id"],
        language_code=result["language_code"],
        chunk_size=400,
        chunk_overlap=60
    )

    print("\nTotal chunks generated:", len(chunks))

    if not chunks:
        print("No chunks generated. Skipping video.")
        return

    # 3. Generate passage embeddings
    print("\nGenerating embeddings...")

    embeddings = embed_passages(chunks)

    print("Embedding shape:", embeddings.shape)

    # 4. Display transcript samples
    print("\nSample transcript content:")
    print(result["transcript"][0]["text"][:500])

    print("\nSample chunks:")

    for chunk in chunks[:3]:
        print(
            f"\nChunk {chunk['chunk_index']} | "
            f"Time: {chunk['start_time']:.2f}s - "
            f"{chunk['end_time']:.2f}s"
        )
        print(chunk["text"][:300])

    # 5. Interactive multilingual retrieval
    while True:

        query = input(
            "\nEnter a question in Hindi, English or Hinglish "
            "(type 'exit' to finish this video):\n> "
        ).strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        # Generate query embedding
        query_embedding = embed_query(query)

        # Calculate cosine similarity
        # Both passage and query vectors are normalized.
        scores = np.dot(embeddings, query_embedding)

        # Retrieve top 5 chunks
        ranked_indices = np.argsort(scores)[::-1][:5]

        print("\nTOP RETRIEVED CHUNKS")
        print("-" * 65)

        for rank, index in enumerate(ranked_indices, start=1):

            chunk = chunks[index]

            print(f"\nRank: {rank}")
            print(f"Similarity: {scores[index]:.4f}")
            print(f"Chunk index: {chunk['chunk_index']}")

            print(
                f"Timestamp: {chunk['start_time']:.2f}s - "
                f"{chunk['end_time']:.2f}s"
            )

            print("Content:")
            print(chunk["text"][:500])


def main():

    for video in VIDEOS:

        try:
            process_video(video)

        except Exception as error:
            print("\nERROR PROCESSING VIDEO:", video["name"])
            print(type(error).__name__, error)

    print("\nReal transcript retrieval experiment completed!")


if __name__ == "__main__":
    main()
