
import logging
from datetime import UTC, datetime

from app.celery_app import celery_app
from app.core.supabase import get_supabase_client
from app.services.document_repository import (
    download_document,
    get_document,
)
from app.services.ingestion import process_document as ingest_document
from app.services.chunk_repository import save_document_chunks

logger = logging.getLogger(__name__)


def update_document_status(
    document_id: str,
    status: str,
    error_message: str | None = None,
) -> None:
    """Update document processing status in Supabase."""
    client = get_supabase_client()

    client.table("documents").update(
        {
            "status": status,
            "error_message": error_message,
            "updated_at": datetime.now(UTC).isoformat(),
        }
    ).eq("id", document_id).execute()


@celery_app.task(
    name="documents.process_document",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def process_document(self, document_id: str) -> dict[str, str | int]:
    """Process a document and persist its chunks and embeddings."""

    try:
        # 1. Retrieve document metadata.
        document = get_document(document_id)

        # 2. Mark document as processing.
        update_document_status(
            document_id=document_id,
            status="processing",
        )

        # 3. Download original file from private Supabase Storage.
        file_bytes = download_document(document["storage_path"])

        # 4. Parse, chunk, and generate embeddings.
        chunks = ingest_document(
            file_bytes=file_bytes,
            filename=document["filename"],
        )

        if not chunks:
            raise ValueError("Document processing produced no chunks.")

        # 5. Persist chunks and embeddings.
        saved_count = save_document_chunks(
            document_id=document["id"],
            organization_id=document["organization_id"],
            chunks=chunks,
        )

        if saved_count != len(chunks):
            raise RuntimeError(
                f"Expected to save {len(chunks)} chunks, "
                f"but saved {saved_count}."
            )

        # 6. Mark document as completed.
        update_document_status(
            document_id=document_id,
            status="indexed",
        )

        logger.info(
            "Document %s processed successfully: %s chunks saved.",
            document_id,
            saved_count,
        )

        return {
            "document_id": document_id,
            "status": "indexed",
            "chunks_saved": saved_count,
        }

    except Exception as exc:
        error_message = str(exc)[:2000] or "Unknown processing error."

        # 7. Final failure: record the error and stop retrying.
        if self.request.retries >= self.max_retries:
            logger.exception(
                "Document %s failed after all retry attempts.",
                document_id,
            )

            try:
                update_document_status(
                    document_id=document_id,
                    status="failed",
                    error_message=error_message,
                )
            except Exception:
                logger.exception(
                    "Could not update final failure status for %s.",
                    document_id,
                )

            raise

        # Keep the document in processing state while retrying.
        try:
            update_document_status(
                document_id=document_id,
                status="processing",
                error_message=error_message,
            )
        except Exception:
            logger.exception(
                "Could not update retry status for %s.",
                document_id,
            )

        logger.warning(
            "Document %s processing failed. Retry %s/%s.",
            document_id,
            self.request.retries + 1,
            self.max_retries,
        )

        raise self.retry(exc=exc)
