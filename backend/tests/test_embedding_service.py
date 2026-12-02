
import numpy as np
import pytest

from app.services.embedding_service import (
    embed_passages,
    embed_query,
    get_embedding_model,
    EMBEDDING_DIMENSION
)


def test_model_loading():

    model1 = get_embedding_model()
    model2 = get_embedding_model()

    # Confirm that the model is loaded only once.
    assert model1 is model2


def test_passage_embeddings():

    chunks = [
        {
            "text": "Artificial intelligence is transforming healthcare."
        },
        {
            "text": "कृत्रिम बुद्धिमत्ता स्वास्थ्य सेवाओं को बदल रही है।"
        },
        {
            "text": "AI healthcare ko improve karne mein help karta hai."
        }
    ]

    embeddings = embed_passages(chunks)

    assert embeddings.shape == (3, EMBEDDING_DIMENSION)
    assert np.allclose(
        np.linalg.norm(embeddings, axis=1),
        1.0,
        atol=1e-5
    )


def test_query_embedding():

    query = "How is AI transforming healthcare?"

    embedding = embed_query(query)

    assert embedding.shape == (EMBEDDING_DIMENSION,)

    assert np.isclose(
        np.linalg.norm(embedding),
        1.0,
        atol=1e-5
    )


def test_empty_passages():

    embeddings = embed_passages([])

    assert embeddings.shape == (0, EMBEDDING_DIMENSION)


def test_empty_query():

    with pytest.raises(ValueError):
        embed_query("   ")


def test_oversized_query():

    long_query = "artificial intelligence " * 600

    with pytest.raises(ValueError):
        embed_query(long_query)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
