
import pytest

from app.services.chunking import Chunk
from app.services.ingestion import process_document


def test_process_document_runs_complete_pipeline(monkeypatch):
    source_text = "First paragraph.\n\nSecond paragraph."

    chunks = [
        Chunk(
            content="First paragraph.",
            chunk_index=0,
            start_char=0,
            end_char=16,
        ),
        Chunk(
            content="Second paragraph.",
            chunk_index=1,
            start_char=18,
            end_char=35,
        ),
    ]

    fake_embeddings = [
        [0.1] * 384,
        [0.2] * 384,
    ]

    def fake_parse_document(file_bytes, filename):
        assert file_bytes == b"fake document"
        assert filename == "document.txt"
        return source_text

    def fake_chunk_text(text, chunk_size, chunk_overlap):
        assert text == source_text
        assert chunk_size == 1000
        assert chunk_overlap == 150
        return chunks

    def fake_encode_texts(texts, batch_size):
        assert texts == [chunk.content for chunk in chunks]
        assert batch_size == 4
        return fake_embeddings

    monkeypatch.setattr(
        "app.services.ingestion.parse_document",
        fake_parse_document,
    )
    monkeypatch.setattr(
        "app.services.ingestion.chunk_text",
        fake_chunk_text,
    )
    monkeypatch.setattr(
        "app.services.ingestion.encode_texts",
        fake_encode_texts,
    )

    result = process_document(
        file_bytes=b"fake document",
        filename="document.txt",
    )

    assert len(result) == 2

    assert result[0].content == "First paragraph."
    assert result[0].chunk_index == 0
    assert result[0].start_char == 0
    assert result[0].end_char == 16
    assert result[0].embedding == fake_embeddings[0]

    assert result[1].content == "Second paragraph."
    assert result[1].chunk_index == 1
    assert result[1].start_char == 18
    assert result[1].end_char == 35
    assert result[1].embedding == fake_embeddings[1]


def test_process_document_returns_empty_list_when_no_chunks(
    monkeypatch,
):
    monkeypatch.setattr(
        "app.services.ingestion.parse_document",
        lambda file_bytes, filename: "",
    )

    monkeypatch.setattr(
        "app.services.ingestion.chunk_text",
        lambda text, chunk_size, chunk_overlap: [],
    )

    def unexpected_embedding_call(*args, **kwargs):
        pytest.fail("Embedding service should not be called.")

    monkeypatch.setattr(
        "app.services.ingestion.encode_texts",
        unexpected_embedding_call,
    )

    result = process_document(
        file_bytes=b"fake document",
        filename="empty.txt",
    )

    assert result == []


def test_process_document_rejects_embedding_count_mismatch(
    monkeypatch,
):
    chunks = [
        Chunk(
            content="First paragraph.",
            chunk_index=0,
            start_char=0,
            end_char=16,
        ),
        Chunk(
            content="Second paragraph.",
            chunk_index=1,
            start_char=18,
            end_char=35,
        ),
    ]

    monkeypatch.setattr(
        "app.services.ingestion.parse_document",
        lambda file_bytes, filename: "Fake document",
    )

    monkeypatch.setattr(
        "app.services.ingestion.chunk_text",
        lambda text, chunk_size, chunk_overlap: chunks,
    )

    monkeypatch.setattr(
        "app.services.ingestion.encode_texts",
        lambda texts, batch_size: [[0.1] * 384],
    )

    with pytest.raises(RuntimeError, match="number of embeddings"):
        process_document(
            file_bytes=b"fake document",
            filename="document.txt",
        )
