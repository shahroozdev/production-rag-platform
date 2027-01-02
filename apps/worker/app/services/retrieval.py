from typing import Any

from app.core.supabase import get_supabase_client
from app.services.embedding import encode_query


DEFAULT_TOP_K = 5
MAX_TOP_K = 50


def search_similar_chunks(
    query: str,
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict[str, Any]]:
    """Retrieve relevant document chunks using vector similarity."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not organization_id.strip():
        raise ValueError("Organization ID is required.")

    if not 1 <= top_k <= MAX_TOP_K:
        raise ValueError(f"top_k must be between 1 and {MAX_TOP_K}.")

    query_embedding = encode_query(query)

    client = get_supabase_client()

    response = client.rpc(
        "match_document_chunks",
        {
            "query_embedding": query_embedding,
            "match_count": top_k,
            "filter_organization_id": organization_id,
            "filter_knowledge_base_id": knowledge_base_id,
        },
    ).execute()

    return response.data or []

def search_keyword_chunks(
    query: str,
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = DEFAULT_TOP_K,
) -> list[dict[str, Any]]:
    """Retrieve relevant document chunks using PostgreSQL full-text search."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not organization_id.strip():
        raise ValueError("Organization ID is required.")

    if not 1 <= top_k <= MAX_TOP_K:
        raise ValueError(f"top_k must be between 1 and {MAX_TOP_K}.")

    client = get_supabase_client()

    response = client.rpc(
        "search_document_chunks",
        {
            "search_query": expand_keyword_query(query),
            "match_count": top_k,
            "filter_organization_id": organization_id,
            "filter_knowledge_base_id": knowledge_base_id,
        },
    ).execute()

    return response.data or []

def expand_keyword_query(query: str) -> str:
    """Expand known RAG acronyms and terminology for keyword retrieval."""

    normalized_query = query.lower()

    if "rrf" in normalized_query:
        if "reciprocal rank fusion" not in normalized_query:
            return f"{query} OR Reciprocal Rank Fusion"

    elif "reciprocal rank fusion" in normalized_query:
        return f"{query} OR RRF"

    return query

def hybrid_search_chunks(
    query: str,
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    """Combine vector and keyword retrieval using Reciprocal Rank Fusion."""

    diagnostic_results = diagnose_hybrid_search(
        query=query,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        top_k=top_k,
        rrf_k=rrf_k,
    )

    return diagnostic_results["results"]


def diagnose_hybrid_search(
    query: str,
    organization_id: str,
    knowledge_base_id: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    rrf_k: int = 60,
    candidate_k: int | None = None,
) -> dict[str, Any]:
    """Return vector, keyword, and fused retrieval rankings for diagnostics."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not organization_id.strip():
        raise ValueError("Organization ID is required.")

    if not 1 <= top_k <= MAX_TOP_K:
        raise ValueError(f"top_k must be between 1 and {MAX_TOP_K}.")

    if rrf_k <= 0:
        raise ValueError("rrf_k must be greater than zero.")

    if candidate_k is None:
        candidate_k = min(top_k * 2, MAX_TOP_K)

    if not top_k <= candidate_k <= MAX_TOP_K:
        raise ValueError(
            f"candidate_k must be between {top_k} and {MAX_TOP_K}."
        )

    vector_results = search_similar_chunks(
        query=query,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        top_k=candidate_k,
    )
    print("\nVECTOR RESULT SAMPLE:")
    print(vector_results[0] if vector_results else "No vector results")

    keyword_results = search_keyword_chunks(
        query=query,
        organization_id=organization_id,
        knowledge_base_id=knowledge_base_id,
        top_k=candidate_k,
    )

    fused_results: dict[str, dict[str, Any]] = {}

    for rank, result in enumerate(vector_results, start=1):
        chunk_id = result["id"]

        fused_results.setdefault(
            chunk_id,
            {
                **result,
                "vector_rank": None,
                "keyword_rank": None,
                "rrf_score": 0.0,
            },
        )

        fused_results[chunk_id]["vector_rank"] = rank
        fused_results[chunk_id]["similarity"] = result["similarity"]
        fused_results[chunk_id]["rrf_score"] += 1 / (rrf_k + rank)

    for rank, result in enumerate(keyword_results, start=1):
        chunk_id = result["id"]

        fused_results.setdefault(
            chunk_id,
            {
                **result,
                "vector_rank": None,
                "keyword_rank": None,
                "rrf_score": 0.0,
            },
        )

        fused_results[chunk_id]["keyword_rank"] = rank
        fused_results[chunk_id]["rank"] = result["rank"]
        fused_results[chunk_id]["rrf_score"] += 1 / (rrf_k + rank)

    ranked_results = sorted(
        fused_results.values(),
        key=lambda result: result["rrf_score"],
        reverse=True,
    )

    return {
        "vector_results": vector_results,
        "keyword_results": keyword_results,
        "fused_results": ranked_results,
        "results": ranked_results[:top_k],
    }
