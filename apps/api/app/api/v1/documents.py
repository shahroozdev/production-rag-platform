from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.celery_client import celery_client
from celery.result import AsyncResult

from app.schemas.tasks import TaskStatusResponse

router = APIRouter(prefix="/documents", tags=["Documents"])


class DocumentIngestionRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=100)


class DocumentIngestionResponse(BaseModel):
    task_id: str
    document_id: str
    status: str


@router.post("/ingest", response_model=DocumentIngestionResponse, status_code=202)
async def ingest_document(
    payload: DocumentIngestionRequest,
) -> DocumentIngestionResponse:
    try:
        task = celery_client.send_task(
            "documents.process_document",
            args=[payload.document_id],
            task_id=str(uuid4()),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Document processing service is unavailable",
        ) from exc

    return DocumentIngestionResponse(
        task_id=task.id,
        document_id=payload.document_id,
        status="queued",
    )

@router.get("/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str) -> TaskStatusResponse:
    task = AsyncResult(task_id, app=celery_client)

    result = None

    if task.successful():
        task_result = task.result

        if isinstance(task_result, dict):
            result = task_result
        else:
            result = {"value": str(task_result)}

    elif task.failed():
        result = {"error": str(task.result)}

    return TaskStatusResponse(
        task_id=task_id,
        status=task.state,
        result=result,
    )
