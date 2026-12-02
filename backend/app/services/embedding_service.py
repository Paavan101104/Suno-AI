
from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer


# Model configuration
MODEL_NAME = "intfloat/multilingual-e5-small"
MODEL_DEVICE = "cpu"
EMBEDDING_DIMENSION = 384
BATCH_SIZE = 16


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """
    Load the embedding model once per Python process.
    Subsequent calls reuse the same model instance.
    """

    print(f"Loading embedding model: {MODEL_NAME}")

    model = SentenceTransformer(
        MODEL_NAME,
        device=MODEL_DEVICE
    )

    model.max_seq_length = 512

    print("Embedding model loaded successfully!")

    return model


def validate_input_tokens(text: str, prefix: str) -> int:
    """
    Validate that the complete prefixed input fits
    within the model's maximum sequence length.
    """

    model = get_embedding_model()

    encoded = model.tokenizer(
        prefix + text,
        add_special_tokens=True,
        truncation=False
    )

    token_count = len(encoded["input_ids"])

    if token_count > model.max_seq_length:
        raise ValueError(
            f"Input contains {token_count} tokens. "
            f"Maximum allowed: {model.max_seq_length}"
        )

    return token_count


def embed_passages(
    chunks: list[dict],
    batch_size: int = BATCH_SIZE
) -> np.ndarray:
    """
    Generate normalized embeddings for transcript chunks.

    Each transcript chunk receives the E5 'passage:' prefix.

    Returns:
        NumPy array with shape (number_of_chunks, 384).
    """

    if not chunks:
        return np.empty((0, EMBEDDING_DIMENSION), dtype=np.float32)

    texts = []

    for index, chunk in enumerate(chunks):

        text = chunk.get("text", "").strip()

        if not text:
            raise ValueError(
                f"Chunk at index {index} contains empty text."
            )

        validate_input_tokens(text, "passage: ")

        texts.append("passage: " + text)

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True
    )

    return embeddings.astype(np.float32)


def embed_query(query: str) -> np.ndarray:
    """
    Generate a normalized embedding for a user query.

    Uses the E5 'query:' prefix.

    Returns:
        NumPy array with shape (384,).
    """

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    validate_input_tokens(query, "query: ")

    model = get_embedding_model()

    embedding = model.encode(
        ["query: " + query],
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    return embedding[0].astype(np.float32)
