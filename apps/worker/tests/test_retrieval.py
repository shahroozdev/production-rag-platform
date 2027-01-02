
from unittest.mock import patch

from app.services.retrieval import (
    expand_keyword_query,
    hybrid_search_chunks,
    search_keyword_chunks,
)

def make_chunk(chunk_id: str, chunk_index: int) -> dict:
    return {
        "id": chunk_id,
        "document_id": "document-1",
        "chunk_index": chunk_index,
        "content": f"Content for chunk {chunk_index}",
        "metadata": {},
        "similarity": 0.9,
        "rank": 0.5,
        "start_offset": 0,
        "end_offset": 100,
        "filename": "test.md",
    }


@patch("app.services.retrieval.search_keyword_chunks")
@patch("app.services.retrieval.search_similar_chunks")
def test_hybrid_search_rewards_chunks_found_by_both_searches(
    mock_vector_search,
    mock_keyword_search,
):
    chunk_a = make_chunk("chunk-a", 0)
    chunk_b = make_chunk("chunk-b", 1)

    mock_vector_search.return_value = [chunk_a, chunk_b]
    mock_keyword_search.return_value = [chunk_a]

    results = hybrid_search_chunks(
        query="test query",
        organization_id="org-1",
    )

    assert len(results) == 2
    assert results[0]["id"] == "chunk-a"
    assert results[0]["vector_rank"] == 1
    assert results[0]["keyword_rank"] == 1
    assert results[1]["id"] == "chunk-b"
    assert results[1]["vector_rank"] == 2
    assert results[1]["keyword_rank"] is None

    assert results[0]["rrf_score"] == 2 / 61
    assert results[1]["rrf_score"] == 1 / 62


@patch("app.services.retrieval.search_keyword_chunks")
@patch("app.services.retrieval.search_similar_chunks")
def test_hybrid_search_combines_unique_results(
    mock_vector_search,
    mock_keyword_search,
):
    chunk_a = make_chunk("chunk-a", 0)
    chunk_b = make_chunk("chunk-b", 1)

    mock_vector_search.return_value = [chunk_a]
    mock_keyword_search.return_value = [chunk_b]

    results = hybrid_search_chunks(
        query="test query",
        organization_id="org-1",
    )

    assert len(results) == 2
    assert {result["id"] for result in results} == {
        "chunk-a",
        "chunk-b",
    }

    assert all(result["rrf_score"] == 1 / 61 for result in results)


def test_hybrid_search_rejects_empty_query():
    try:
        hybrid_search_chunks(
            query="   ",
            organization_id="org-1",
        )
    except ValueError as exc:
        assert "query cannot be empty" in str(exc)
    else:
        raise AssertionError("Expected ValueError for empty query")


def test_hybrid_search_rejects_invalid_top_k():
    try:
        hybrid_search_chunks(
            query="test",
            organization_id="org-1",
            top_k=0,
        )
    except ValueError as exc:
        assert "top_k" in str(exc)
    else:
        raise AssertionError("Expected ValueError for invalid top_k")

@patch("app.services.retrieval.search_keyword_chunks")
@patch("app.services.retrieval.search_similar_chunks")
def test_diagnostic_search_accepts_custom_candidate_depth(
    mock_vector_search,
    mock_keyword_search,
):
    from app.services.retrieval import diagnose_hybrid_search

    mock_vector_search.return_value = []
    mock_keyword_search.return_value = []

    results = diagnose_hybrid_search(
        query="test query",
        organization_id="org-1",
        top_k=5,
        candidate_k=20,
    )

    assert results["results"] == []

    mock_vector_search.assert_called_once()
    mock_keyword_search.assert_called_once()

    assert mock_vector_search.call_args.kwargs["top_k"] == 20
    assert mock_keyword_search.call_args.kwargs["top_k"] == 20
    
def test_diagnostic_search_rejects_candidate_depth_smaller_than_top_k():
    from app.services.retrieval import diagnose_hybrid_search

    try:
        diagnose_hybrid_search(
            query="test query",
            organization_id="org-1",
            top_k=5,
            candidate_k=3,
        )
    except ValueError as exc:
        assert "candidate_k" in str(exc)
    else:
        raise AssertionError("Expected ValueError")
    
@patch("app.services.retrieval.get_supabase_client")
def test_keyword_search_calls_supabase_rpc(mock_get_client):
    mock_client = mock_get_client.return_value
    mock_response = mock_client.rpc.return_value.execute.return_value
    mock_response.data = [
        make_chunk("chunk-a", 0),
    ]

    results = search_keyword_chunks(
        query="Reciprocal Rank Fusion",
        organization_id="org-1",
        knowledge_base_id="kb-1",
        top_k=10,
    )

    assert len(results) == 1
    assert results[0]["id"] == "chunk-a"

    mock_client.rpc.assert_called_once_with(
        "search_document_chunks",
        {
            "search_query": "Reciprocal Rank Fusion OR RRF",
            "match_count": 10,
            "filter_organization_id": "org-1",
            "filter_knowledge_base_id": "kb-1",
        },
    )
    
def test_expand_keyword_query_expands_rrf_acronym():
    result = expand_keyword_query(
        "Why does RRF combine rankings?"
    )

    assert result == (
        "Why does RRF combine rankings? OR Reciprocal Rank Fusion"
    )


def test_expand_keyword_query_expands_full_term():
    result = expand_keyword_query(
        "How does Reciprocal Rank Fusion work?"
    )

    assert result == (
        "How does Reciprocal Rank Fusion work? OR RRF"
    )


def test_expand_keyword_query_preserves_unrelated_query():
    query = "What is an embedding model?"

    assert expand_keyword_query(query) == query
    
    
    
