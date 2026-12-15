from app.celery_app import celery_app


@celery_app.task(
    name="documents.process_document",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
)
def process_document(self, document_id: str) -> dict[str, str]:
    """
    Initial document processing task.

    Actual parsing, chunking, embedding, and indexing
    will be implemented in subsequent stages.
    """
    return {
        "document_id": document_id,
        "status": "processing_started",
    }
