
import re


def clean_text(text: str) -> str:
    """
    Clean unnecessary whitespace while preserving
    the original language and wording.
    """

    if not isinstance(text, str):
        return ""

    # Remove leading and trailing whitespace
    text = text.strip()

    # Replace multiple spaces, tabs and newlines
    # with a single space
    text = re.sub(r"\s+", " ", text)

    return text


def clean_transcript_segments(segments: list[dict]) -> list[dict]:
    """
    Clean transcript segments while preserving
    timestamps and their original order.
    """

    cleaned_segments = []

    for segment in segments:

        text = clean_text(segment.get("text", ""))

        # Ignore empty segments
        if not text:
            continue

        start = float(segment.get("start", 0))
        duration = float(segment.get("duration", 0))

        cleaned_segments.append({
            "text": text,
            "start": start,
            "duration": duration
        })

    return cleaned_segments


def transcript_to_text(segments: list[dict]) -> str:
    """
    Convert cleaned transcript segments into
    a single text document.
    """

    transcript_text = []

    for segment in segments:

        timestamp = segment["start"]
        text = segment["text"]

        transcript_text.append(
            f"[{timestamp:.2f}] {text}"
        )

    return "\n".join(transcript_text)
