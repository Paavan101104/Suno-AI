
from transformers import AutoTokenizer


# E5 model configuration
MODEL_NAME = "intfloat/multilingual-e5-small"
MAX_MODEL_TOKENS = 512
PASSAGE_PREFIX = "passage: "

# Load the actual tokenizer used by E5
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)


def count_tokens(text: str) -> int:
    """Count text tokens without adding special tokens."""
    return len(
        tokenizer.encode(text, add_special_tokens=False)
    )


def count_model_input_tokens(text: str) -> int:
    """Count tokens after adding the E5 passage prefix and special tokens."""
    encoded = tokenizer(
        PASSAGE_PREFIX + text,
        add_special_tokens=True,
        truncation=False
    )
    return len(encoded["input_ids"])


def get_overlap_segments(
    segments: list[dict],
    overlap_tokens: int
) -> list[dict]:
    """Select trailing segments within the requested overlap budget."""

    if overlap_tokens <= 0:
        return []

    overlap = []

    for segment in reversed(segments):
        candidate = [segment] + overlap
        candidate_text = " ".join(
            item["text"] for item in candidate
        )

        if count_tokens(candidate_text) > overlap_tokens:
            break

        overlap = candidate

    return overlap


def split_long_segment(
    segment: dict,
    max_tokens: int
) -> list[dict]:
    """
    Split an oversized caption into smaller pieces.
    Every piece retains the original caption timestamp.
    """

    token_ids = tokenizer.encode(
        segment["text"],
        add_special_tokens=False
    )

    if len(token_ids) <= max_tokens:
        return [segment]

    pieces = []

    for start in range(0, len(token_ids), max_tokens):
        piece_ids = token_ids[start:start + max_tokens]
        piece_text = tokenizer.decode(
            piece_ids,
            skip_special_tokens=True
        ).strip()

        if piece_text:
            pieces.append({
                "text": piece_text,
                "start": segment["start"],
                "duration": segment["duration"]
            })

    return pieces


def create_chunk(
    segments: list[dict],
    chunk_index: int,
    video_id: str,
    language_code: str
) -> dict:
    """Create a structured transcript chunk."""

    text = " ".join(
        segment["text"] for segment in segments
    )

    start_time = segments[0]["start"]
    last_segment = segments[-1]

    end_time = (
        last_segment["start"] + last_segment["duration"]
    )

    model_input_tokens = count_model_input_tokens(text)

    if model_input_tokens > MAX_MODEL_TOKENS:
        raise ValueError(
            f"Chunk exceeds E5 limit: {model_input_tokens} tokens"
        )

    return {
        "chunk_index": chunk_index,
        "video_id": video_id,
        "language_code": language_code,
        "text": text,
        "start_time": start_time,
        "end_time": end_time,
        "token_count": count_tokens(text),
        "model_input_tokens": model_input_tokens,
        "segment_count": len(segments)
    }


def chunk_transcript(
    segments: list[dict],
    video_id: str,
    language_code: str,
    chunk_size: int = 400,
    chunk_overlap: int = 60
) -> list[dict]:
    """
    Divide transcript segments into E5-compatible chunks.

    - Uses the actual E5 tokenizer.
    - Targets 400 content tokens per chunk.
    - Preserves approximately 60 tokens of overlap.
    - Includes the passage prefix and special tokens in the
      final 512-token model input limit.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if chunk_size >= MAX_MODEL_TOKENS:
        raise ValueError(
            "chunk_size must be smaller than the model's 512-token limit"
        )

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative "
            "and smaller than chunk_size"
        )

    chunks = []
    current_segments = []

    # Reserve enough room for the prefix and special tokens.
    empty_input_tokens = count_model_input_tokens("")
    available_content_tokens = MAX_MODEL_TOKENS - empty_input_tokens

    if chunk_size > available_content_tokens:
        raise ValueError(
            f"chunk_size cannot exceed {available_content_tokens} "
            "content tokens for this model"
        )

    for original_segment in segments:

        text = original_segment.get("text", "").strip()

        if not text:
            continue

        segment = {
            "text": text,
            "start": float(original_segment.get("start", 0)),
            "duration": float(original_segment.get("duration", 0))
        }

        # Split unusually long individual captions.
        segment_pieces = split_long_segment(
            segment,
            chunk_size
        )

        for piece in segment_pieces:

            candidate_segments = current_segments + [piece]
            candidate_text = " ".join(
                item["text"] for item in candidate_segments
            )

            # Start a new chunk if the target size is exceeded.
            if (
                current_segments
                and count_tokens(candidate_text) > chunk_size
            ):

                chunks.append(
                    create_chunk(
                        current_segments,
                        len(chunks),
                        video_id,
                        language_code
                    )
                )

                current_segments = get_overlap_segments(
                    current_segments,
                    chunk_overlap
                )

                # Check whether overlap plus the next piece fits.
                candidate_segments = current_segments + [piece]
                candidate_text = " ".join(
                    item["text"] for item in candidate_segments
                )

                if count_tokens(candidate_text) > chunk_size:
                    current_segments = []
                    candidate_segments = [piece]

            current_segments = candidate_segments

    # Save the final chunk.
    if current_segments:
        chunks.append(
            create_chunk(
                current_segments,
                len(chunks),
                video_id,
                language_code
            )
        )

    return chunks
