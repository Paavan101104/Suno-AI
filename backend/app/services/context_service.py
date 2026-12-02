
from typing import Any

from app.database.connection import get_supabase_client


def format_timestamp(seconds: float) -> str:
    """Convert seconds into HH:MM:SS format."""

    seconds = max(0, int(seconds))

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{remaining_seconds:02d}"
    )


def expand_context_chunks(
    chunks: list[dict],
    video_id: str,
    window: int = 1,
    max_chunks: int = 20,
) -> list[dict]:
    """
    Expand retrieved chunks with neighbouring transcript chunks.

    Core retrieved chunks are prioritized.
    Neighbouring chunks provide surrounding discussion.
    Results are returned chronologically.
    """

    if not chunks:
        return []

    if not video_id:
        raise ValueError("Video ID is required.")

    if window < 0:
        raise ValueError("Window cannot be negative.")

    if max_chunks < 1:
        raise ValueError("max_chunks must be at least 1.")

    client = get_supabase_client()

    # Preserve the strongest retrieved chunks.
    core_chunks = sorted(
        chunks,
        key=lambda item: item.get(
            "rerank_score",
            item.get("rrf_score", 0),
        ) or 0,
        reverse=True,
    )[:max_chunks]

    selected: dict[int, dict] = {}

    for chunk in core_chunks:
        index = int(chunk["chunk_index"])

        selected[index] = {
            **chunk,
            "context_role": "core",
        }

    neighbours: dict[int, dict] = {}

    for chunk in core_chunks:
        center = int(chunk["chunk_index"])

        response = (
            client.table("transcript_chunks")
            .select(
                "id, chunk_index, content, start_time, end_time, "
                "language_code, token_count, segment_count, metadata"
            )
            .eq("video_id", video_id)
            .gte("chunk_index", max(0, center - window))
            .lte("chunk_index", center + window)
            .execute()
        )

        for item in response.data or []:
            index = int(item["chunk_index"])

            if index in selected:
                continue

            if index not in neighbours:
                neighbours[index] = {
                    **item,
                    "context_role": "neighbour",
                    "rerank_score": None,
                    "vector_similarity": None,
                    "rrf_score": None,
                    "similarity": None,
                }

    # Prioritize neighbours nearest to a core chunk.
    core_indices = list(selected.keys())

    ranked_neighbours = sorted(
        neighbours.values(),
        key=lambda item: min(
            abs(int(item["chunk_index"]) - core_index)
            for core_index in core_indices
        ),
    )

    remaining_slots = max_chunks - len(selected)

    for chunk in ranked_neighbours[:remaining_slots]:
        selected[int(chunk["chunk_index"])] = chunk

    return sorted(
        selected.values(),
        key=lambda item: int(item["chunk_index"]),
    )


def assemble_context(
    chunks: list[dict],
    youtube_video_id: str,
    max_context_chars: int = 18000,
) -> dict[str, Any]:
    """
    Assemble transcript chunks into LLM context and source metadata.

    Source IDs are generated in chronological order.
    Each source includes a timestamp and YouTube URL.
    """

    if not youtube_video_id or not youtube_video_id.strip():
        raise ValueError("YouTube video ID cannot be empty.")

    if max_context_chars <= 0:
        raise ValueError(
            "max_context_chars must be greater than zero."
        )

    if not chunks:
        return {
            "context": "",
            "sources": [],
            "total_chunks": 0,
            "included_chunks": 0,
            "truncated": False,
            "context_characters": 0,
        }

    sorted_chunks = sorted(
        chunks,
        key=lambda chunk: float(chunk["start_time"]),
    )

    context_parts = []
    sources = []

    current_length = 0
    truncated = False

    for chunk in sorted_chunks:
        content = str(chunk.get("content") or "").strip()

        if not content:
            continue

        start_time = float(chunk["start_time"])
        end_time = float(chunk["end_time"])

        source_id = f"S{len(sources) + 1}"

        timestamp = format_timestamp(start_time)
        end_timestamp = format_timestamp(end_time)

        youtube_url = (
            f"https://www.youtube.com/watch?v={youtube_video_id}"
            f"&t={int(start_time)}s"
        )

        source_header = (
            f"[Source ID: {source_id}]\n"
            f"[Timestamp: {timestamp} - {end_timestamp}]\n"
            f"[Source URL: {youtube_url}]"
        )

        separator = "\n\n"
        remaining = max_context_chars - current_length
        available_content_chars = (
            remaining - len(separator) - len(source_header) - 1
        )

        if available_content_chars <= 0:
            truncated = True
            break

        partial = len(content) > available_content_chars

        included_content = content[:available_content_chars]

        section = f"{source_header}\n{included_content}"

        context_parts.append(section)

        sources.append({
            "source_id": source_id,
            "chunk_index": chunk["chunk_index"],
            "start_time": start_time,
            "end_time": end_time,
            "timestamp": timestamp,
            "end_timestamp": end_timestamp,
            "youtube_url": youtube_url,
            "content": included_content,
            "similarity": chunk.get(
                "similarity",
                chunk.get("vector_similarity"),
            ),
            "rerank_score": chunk.get("rerank_score"),
            "context_role": chunk.get("context_role", "core"),
            "truncated": partial,
        })

        current_length += len(separator) + len(section)

        if partial:
            truncated = True
            break

    context = separator.join(context_parts)

    return {
        "context": context,
        "sources": sources,
        "total_chunks": len(chunks),
        "included_chunks": len(sources),
        "truncated": truncated,
        "context_characters": len(context),
    }
