from typing import Any

from app.core.supabase import get_supabase_client


def get_document(document_id: str) -> dict[str, Any]:
    """Retrieve a document record from Supabase."""

    client = get_supabase_client()

    response = (
        client.table("documents")
        .select(
            "id, organization_id, knowledge_base_id, filename, "
            "storage_path, mime_type, file_size_bytes, status"
        )
        .eq("id", document_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError(f"Document not found: {document_id}")

    return response.data[0]


def download_document(storage_path: str) -> bytes:
    """Download a document from the private Supabase Storage bucket."""

    client = get_supabase_client()

    return client.storage.from_("knowledge-documents").download(storage_path)