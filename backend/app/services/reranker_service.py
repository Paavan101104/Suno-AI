
from functools import lru_cache
from typing import Any

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer


RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"

# Keep reranking on CPU initially to avoid competing
# with other GPU workloads on a 6 GB GPU.
RERANKER_DEVICE = "cpu"

MAX_LENGTH = 512
BATCH_SIZE = 8


@lru_cache(maxsize=1)
def load_reranker():
    """
    Load the multilingual cross-encoder once.
    """

    print(f"Loading reranker model: {RERANKER_MODEL}")

    tokenizer = AutoTokenizer.from_pretrained(RERANKER_MODEL)

    model = AutoModelForSequenceClassification.from_pretrained(
        RERANKER_MODEL
    )

    model.to(RERANKER_DEVICE)
    model.eval()

    print("Reranker model loaded successfully.")

    return tokenizer, model


def rerank_chunks(
    query: str,
    chunks: list[dict[str, Any]],
    top_k: int = 10
) -> list[dict[str, Any]]:
    """
    Rerank retrieved chunks by evaluating the relevance
    of each query-passage pair using a cross-encoder.
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if not chunks:
        return []

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    tokenizer, model = load_reranker()

    valid_chunks = [
        chunk for chunk in chunks
        if chunk.get("content") and chunk["content"].strip()
    ]

    if not valid_chunks:
        return []

    scores = []

    with torch.inference_mode():

        for start in range(0, len(valid_chunks), BATCH_SIZE):

            batch = valid_chunks[start:start + BATCH_SIZE]

            passages = [
                chunk["content"] for chunk in batch
            ]

            encoded = tokenizer(
                [query.strip()] * len(passages),
                passages,
                padding=True,
                truncation=True,
                max_length=MAX_LENGTH,
                return_tensors="pt"
            )

            encoded = {
                key: value.to(RERANKER_DEVICE)
                for key, value in encoded.items()
            }

            logits = model(**encoded).logits

            batch_scores = logits.view(-1).float().tolist()

            scores.extend(batch_scores)

    reranked = []

    for chunk, score in zip(valid_chunks, scores):
        updated_chunk = dict(chunk)

        updated_chunk["rerank_score"] = float(score)

        reranked.append(updated_chunk)

    reranked.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return reranked[:top_k]
