
import numpy as np

from app.services.ingestion import process_document

document_text = """
Production RAG systems combine document processing,
semantic search, and large language models.

Document chunking divides long documents into smaller
sections that can be retrieved efficiently.

Vector embeddings represent text as numerical vectors
for semantic similarity search.
"""

print("Starting real document ingestion...")

results = process_document(
    file_bytes=document_text.encode("utf-8"),
    filename="rag-guide.txt",
    chunk_size=150,
    chunk_overlap=30,
    batch_size=2,
)

assert len(results) > 0

for chunk in results:
    assert chunk.content
    assert chunk.embedding
    assert len(chunk.embedding) == 384

    print(
        f"Chunk {chunk.chunk_index}: "
        f"{len(chunk.content)} characters, "
        f"offsets {chunk.start_char}-{chunk.end_char}, "
        f"embedding dimensions {len(chunk.embedding)}"
    )

    assert np.isfinite(chunk.embedding).all()
    assert np.isclose(
        np.linalg.norm(chunk.embedding),
        1.0,
        atol=1e-5,
    )

print("\nTotal chunks:", len(results))
print("Real ingestion pipeline: PASSED")
