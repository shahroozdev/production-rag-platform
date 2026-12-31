from app.core.supabase import get_supabase_client
from app.services.ingestion import EmbeddedChunk


EMBEDDING_MODEL = "all-MiniLM-L6-v2"
BATCH_SIZE = 100


def save_document_chunks(
    document_id: str,
    organization_id: str,
    chunks: list[EmbeddedChunk],
) -> int:
    """Persist document chunks and embeddings idempotently."""

    client = get_supabase_client()

    # Prepare database records.
    records = [
        {
            "document_id": document_id,
            "organization_id": organization_id,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "embedding": chunk.embedding,
            "start_offset": chunk.start_char,
            "end_offset": chunk.end_char,
            "embedding_model": EMBEDDING_MODEL,
            "metadata": {},
        }
        for chunk in chunks
    ]

    # Insert or update chunks in batches.
    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start : start + BATCH_SIZE]

        (
            client.table("document_chunks")
            .upsert(
                batch,
                on_conflict="document_id,chunk_index",
            )
            .execute()
        )

    # Remove stale chunks only after all upserts succeed.
    # This handles documents that produce fewer chunks on reprocessing.
    (
        client.table("document_chunks")
        .delete()
        .eq("document_id", document_id)
        .eq("organization_id", organization_id)
        .gte("chunk_index", len(chunks))
        .execute()
    )

    return len(chunks)