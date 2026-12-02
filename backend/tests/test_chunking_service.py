
import pytest

from app.services.chunking_service import (
    count_tokens,
    count_model_input_tokens,
    chunk_transcript,
    MAX_MODEL_TOKENS
)


def test_count_tokens():
    result = count_tokens("Hello world")
    assert result > 0


def test_chunk_transcript():

    # Create enough content to force multiple chunks.
    segments = [
        {
            "text": (
                f"Segment number {i} contains information "
                "about artificial intelligence and machine learning."
            ),
            "start": float(i * 2),
            "duration": 2.0
        }
        for i in range(100)
    ]

    chunks = chunk_transcript(
        segments=segments,
        video_id="test123",
        language_code="en",
        chunk_size=100,
        chunk_overlap=20
    )

    assert len(chunks) > 1

    # Verify metadata
    assert chunks[0]["video_id"] == "test123"
    assert chunks[0]["language_code"] == "en"

    # Verify timestamps
    assert chunks[0]["start_time"] == 0.0
    assert chunks[-1]["end_time"] == 200.0

    # Verify token limits
    for chunk in chunks:
        assert chunk["model_input_tokens"] <= MAX_MODEL_TOKENS

        assert (
            count_model_input_tokens(chunk["text"])
            == chunk["model_input_tokens"]
        )

    # Verify sequential indexing
    for index, chunk in enumerate(chunks):
        assert chunk["chunk_index"] == index


def test_overlap():

    segments = [
        {
            "text": " ".join(["hello"] * 10),
            "start": float(i),
            "duration": 1.0
        }
        for i in range(8)
    ]

    chunks = chunk_transcript(
        segments=segments,
        video_id="test123",
        language_code="en",
        chunk_size=50,
        chunk_overlap=15
    )

    assert len(chunks) > 1

    # At least some context should be shared.
    assert any(
        segment["text"] in chunks[0]["text"]
        for segment in segments
    )

    assert chunks[1]["start_time"] <= chunks[0]["end_time"]


def test_long_segment():

    segments = [
        {
            "text": " ".join(["artificial intelligence"] * 300),
            "start": 10.0,
            "duration": 20.0
        }
    ]

    chunks = chunk_transcript(
        segments=segments,
        video_id="test123",
        language_code="en",
        chunk_size=100,
        chunk_overlap=20
    )

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk["model_input_tokens"] <= MAX_MODEL_TOKENS

    assert all(chunk["start_time"] == 10.0 for chunk in chunks)


def test_invalid_chunk_size():

    with pytest.raises(ValueError):
        chunk_transcript(
            segments=[],
            video_id="test123",
            language_code="en",
            chunk_size=0
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
