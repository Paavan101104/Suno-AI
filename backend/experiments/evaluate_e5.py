
from sentence_transformers import SentenceTransformer
import numpy as np


# Model configuration
MODEL_NAME = "intfloat/multilingual-e5-small"

print("Loading embedding model...")

model = SentenceTransformer(
    MODEL_NAME,
    device="cpu"
)

print("Model loaded successfully!")

print("Maximum sequence length:", model.max_seq_length)


# Sample transcript passages
passages = [
    "महाराज जी के अनुसार मन को नियंत्रित करने के लिए नियमित नाम जप, सत्संग और अभ्यास आवश्यक हैं।",

    "Regular meditation and spiritual practice can help a person develop better control over their mind.",

    "Mann ko shaant rakhne ke liye roz naam jap aur bhagwan ka smaran karna chahiye.",

    "Regular exercise and protein intake are important for muscle growth and physical fitness."
]


# Sample user queries
queries = [
    "How can I control my mind?",
    "मन को शांत कैसे रखा जा सकता है?",
    "Mind ko control kaise karein?"
]


# Add E5-specific prefixes
passage_inputs = [
    "passage: " + passage
    for passage in passages
]

query_inputs = [
    "query: " + query
    for query in queries
]


print("\nGenerating passage embeddings...")

passage_embeddings = model.encode(
    passage_inputs,
    normalize_embeddings=True,
    convert_to_numpy=True
)


print("Generating query embeddings...")

query_embeddings = model.encode(
    query_inputs,
    normalize_embeddings=True,
    convert_to_numpy=True
)


# Verify embedding dimensions
print("\nEmbedding Information")

print("Passage embeddings:", passage_embeddings.shape)
print("Query embeddings:", query_embeddings.shape)


# Cosine similarity using normalized vectors
similarity_matrix = np.dot(
    query_embeddings,
    passage_embeddings.T
)


print("\nRetrieval Results")

for i, query in enumerate(queries):

    print("\nQuery:", query)

    ranked_indices = np.argsort(
        similarity_matrix[i]
    )[::-1]

    for rank, index in enumerate(ranked_indices, start=1):

        print(
            f"Rank {rank}: "
            f"Score = {similarity_matrix[i][index]:.4f}"
        )

        print("Passage:", passages[index])


# Check vector normalization
norms = np.linalg.norm(
    passage_embeddings,
    axis=1
)

print("\nVector Norms:", norms)

print("\nEmbedding experiment completed!")
