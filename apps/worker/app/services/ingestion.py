
from dataclasses import dataclass

from app.services.chunking import Chunk, chunk_text
from app.services.document_parser import parse_document
from app.services.embedding import encode_texts


@dataclass(frozen=True)
class EmbeddedChunk:
    content: str
    chunk_index: int
    start_char: int
    end_char: int
    embedding: list[float]


def process_document(
    file_bytes: bytes,
    filename: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
    batch_size: int = 4,
) -> list[EmbeddedChunk]:
    """Parse, chunk, and generate embeddings for a document."""

    # Stage 1: Extract and normalize document text.
    extracted_text = parse_document(file_bytes, filename)

    # Stage 2: Split the text into source-aware chunks.
    chunks: list[Chunk] = chunk_text(
        extracted_text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    if not chunks:
        return []

    # Stage 3: Generate embeddings in the same order as chunks.
    embeddings = encode_texts(
        [chunk.content for chunk in chunks],
        batch_size=batch_size,
    )

    if len(embeddings) != len(chunks):
        raise RuntimeError(
            "The number of embeddings does not match the number of chunks."
        )

    # Stage 4: Combine chunk metadata and embeddings.
    return [
        EmbeddedChunk(
            content=chunk.content,
            chunk_index=chunk.chunk_index,
            start_char=chunk.start_char,
            end_char=chunk.end_char,
            embedding=embedding,
        )
        for chunk, embedding in zip(chunks, embeddings)
    ]
