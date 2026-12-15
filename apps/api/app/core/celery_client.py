from celery import Celery

celery_client = Celery(
    "production_rag_api",
    broker="redis://localhost:6379/0",
)

celery_client.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_default_queue="document_processing",
)
