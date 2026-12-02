
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.context_service import assemble_context
from app.services.llm_service import generate_answer


VIDEO_ID = "9c23537e-36da-49d9-9ca5-1fdc74ecf709"

TEST_CASES = [
    {
        "name": "English factual question",
        "question": "What are the four communication skills discussed in the video?",
        "language": "English"
    },
    {
        "name": "Hindi question",
        "question": "रिश्तों में बेहतर बातचीत करने के लिए क्या करना चाहिए?",
        "language": "Hindi"
    },
    {
        "name": "Hinglish question",
        "question": "Body language improve karne ke liye speaker kya suggest karta hai?",
        "language": "Hinglish"
    },
    {
        "name": "Out-of-context question",
        "question": "What is the capital of Japan?",
        "language": "English"
    },
    {
        "name": "Timestamp evaluation",
        "question": "What is the 30-day plan discussed in the video?",
        "language": "English"
    }
]


def run_evaluation():

    for index, test in enumerate(TEST_CASES, start=1):

        print("\n" + "=" * 75)
        print(f"TEST {index}: {test['name']}")
        print("=" * 75)

        question = test["question"]
        language = test["language"]

        print("\nQuestion:", question)
        print("Expected response language:", language)

        # 1. Retrieve relevant chunks
        chunks = retrieve_relevant_chunks(
            query=question,
            video_id=VIDEO_ID,
            top_k=5
        )

        print(f"\nRetrieved chunks: {len(chunks)}")

        if not chunks:
            print("No chunks retrieved. Skipping this test.")
            continue

        # 2. Assemble context
        context_data = assemble_context(
            chunks=chunks,
            youtube_video_id=VIDEO_ID,
            max_context_chars=12000
        )

        # 3. Generate answer
        result = generate_answer(
            question=question,
            context=context_data["context"],
            response_language=language
        )

        print("\nGENERATED ANSWER")
        print("-" * 60)
        print(result["answer"])

        # 4. Display source information
        print("\nRETRIEVED SOURCES")
        print("-" * 60)

        for source in context_data["sources"]:
            print(
                f"Chunk: {source['chunk_index']} | "
                f"Time: {source['timestamp']} | "
                f"Similarity: {source['similarity']:.4f}"
            )
            print("URL:", source["youtube_url"])
            print("Text:", source.get("content", "Not available")[:300])
            print()

        print("TOKEN USAGE:", result["usage"])
        print("MODEL:", result["model"])


if __name__ == "__main__":
    run_evaluation()
