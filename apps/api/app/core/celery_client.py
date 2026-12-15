
from celery import Celery

celery_client = Celery(
    "production_rag_api",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
)

celery_client.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_default_queue="document_processing",
    result_expires=3600,
)
