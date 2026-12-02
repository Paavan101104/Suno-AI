
from typing import Any

from app.database.connection import get_supabase_client
from app.services.embedding_service import embed_query
from app.services.reranker_service import rerank_chunks


# --------------------------------------------------
# RECIPROCAL RANK FUSION
# --------------------------------------------------

def reciprocal_rank_fusion(
    vector_results: list[dict],
    keyword_results: list[dict],
    final_k: int = 20,
    rrf_constant: int = 60
) -> list[dict[str, Any]]:
    """
    Combine vector and keyword rankings using RRF.

    RRF score = 1 / (constant + rank)
    """

    combined: dict[str, dict[str, Any]] = {}

    # Process vector search rankings.
    for rank, item in enumerate(vector_results, start=1):
        chunk_id = str(item["id"])

        combined[chunk_id] = {
            **item,
            "vector_rank": rank,
            "keyword_rank": None,
            "vector_similarity": item.get("similarity"),
            "keyword_score": None,
            "rrf_score": 1.0 / (rrf_constant + rank)
        }

    # Process keyword search rankings.
    for rank, item in enumerate(keyword_results, start=1):
        chunk_id = str(item["id"])

        if chunk_id not in combined:
            combined[chunk_id] = {
                **item,
                "vector_rank": None,
                "keyword_rank": rank,
                "vector_similarity": None,
                "keyword_score": item.get("keyword_score"),
                "rrf_score": 0.0
            }
        else:
            combined[chunk_id]["keyword_rank"] = rank
            combined[chunk_id]["keyword_score"] = item.get(
                "keyword_score"
            )

        combined[chunk_id]["rrf_score"] += (
            1.0 / (rrf_constant + rank)
        )

    ranked_results = sorted(
        combined.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return ranked_results[:final_k]


# --------------------------------------------------
# HYBRID RETRIEVAL
# --------------------------------------------------

def retrieve_relevant_chunks(
    query: str,
    video_id: str,
    top_k: int = 20,
    vector_k: int = 20,
    keyword_k: int = 20
) -> list[dict[str, Any]]:
    """
    Retrieve transcript chunks using:
    1. Dense vector search
    2. PostgreSQL full-text keyword search
    3. Reciprocal Rank Fusion
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if not video_id:
        raise ValueError("Video ID is required.")

    if not 1 <= top_k <= 50:
        raise ValueError("top_k must be between 1 and 50.")

    if not 1 <= vector_k <= 50:
        raise ValueError("vector_k must be between 1 and 50.")

    if not 1 <= keyword_k <= 50:
        raise ValueError("keyword_k must be between 1 and 50.")

    client = get_supabase_client()

    # ----------------------------------------------
    # 1. DENSE VECTOR SEARCH
    # ----------------------------------------------

    query_embedding = embed_query(query)

    vector_response = client.rpc(
        "match_transcript_chunks",
        {
            "query_embedding": query_embedding.tolist(),
            "match_video_id": video_id,
            "match_count": vector_k
        }
    ).execute()

    vector_results = vector_response.data or []

    # ----------------------------------------------
    # 2. KEYWORD SEARCH
    # ----------------------------------------------

    keyword_response = client.rpc(
        "search_transcript_chunks",
        {
            "search_query": query.strip(),
            "match_video_id": video_id,
            "match_count": keyword_k
        }
    ).execute()

    keyword_results = keyword_response.data or []

    # ----------------------------------------------
    # 3. COMBINE RESULTS USING RRF
    # ----------------------------------------------

    final_results = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        final_k=top_k
    )

    return final_results




def retrieve_relevant_chunks(
    query: str,
    video_id: str,
    top_k: int = 8,
    vector_k: int = 30,
    keyword_k: int = 30,
    candidate_k: int = 30
) -> list[dict[str, Any]]:
    """
    Complete retrieval pipeline:

    1. Dense vector retrieval
    2. PostgreSQL keyword retrieval
    3. Reciprocal Rank Fusion
    4. Cross-encoder reranking
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if not video_id:
        raise ValueError("Video ID is required.")

    if not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20.")

    client = get_supabase_client()

    # ----------------------------------------------
    # 1. VECTOR SEARCH
    # ----------------------------------------------

    query_embedding = embed_query(query)

    vector_response = client.rpc(
        "match_transcript_chunks",
        {
            "query_embedding": query_embedding.tolist(),
            "match_video_id": video_id,
            "match_count": vector_k
        }
    ).execute()

    vector_results = vector_response.data or []

    # ----------------------------------------------
    # 2. KEYWORD SEARCH
    # ----------------------------------------------

    keyword_response = client.rpc(
        "search_transcript_chunks",
        {
            "search_query": query.strip(),
            "match_video_id": video_id,
            "match_count": keyword_k
        }
    ).execute()

    keyword_results = keyword_response.data or []

    # ----------------------------------------------
    # 3. RECIPROCAL RANK FUSION
    # ----------------------------------------------

    candidates = reciprocal_rank_fusion(
        vector_results=vector_results,
        keyword_results=keyword_results,
        final_k=candidate_k
    )

    if not candidates:
        return []

    # ----------------------------------------------
    # 4. CROSS-ENCODER RERANKING
    # ----------------------------------------------

    final_results = rerank_chunks(
        query=query,
        chunks=candidates,
        top_k=top_k
    )

    return final_results
