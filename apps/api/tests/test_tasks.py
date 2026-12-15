
from fastapi.testclient import TestClient

from app.main import app
from app.api.v1 import documents

client = TestClient(app)


class FakeAsyncResult:
    def __init__(self, task_id: str, app=None) -> None:
        self.id = task_id
        self.state = "SUCCESS"
        self.result = {
            "document_id": "test-document",
            "status": "processing_started",
        }

    def successful(self) -> bool:
        return self.state == "SUCCESS"

    def failed(self) -> bool:
        return self.state == "FAILURE"


def test_get_successful_task_status(monkeypatch) -> None:
    monkeypatch.setattr(
        documents,
        "AsyncResult",
        FakeAsyncResult,
    )

    response = client.get(
        "/api/v1/documents/tasks/test-task-123"
    )

    assert response.status_code == 200
    assert response.json() == {
        "task_id": "test-task-123",
        "status": "SUCCESS",
        "result": {
            "document_id": "test-document",
            "status": "processing_started",
        },
    }


def test_get_pending_task_status(monkeypatch) -> None:
    class PendingTask(FakeAsyncResult):
        def __init__(self, task_id: str, app=None) -> None:
            super().__init__(task_id, app)
            self.state = "PENDING"

    monkeypatch.setattr(
        documents,
        "AsyncResult",
        PendingTask,
    )

    response = client.get(
        "/api/v1/documents/tasks/pending-task"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PENDING"
    assert response.json()["result"] is None


def test_get_failed_task_status(monkeypatch) -> None:
    class FailedTask(FakeAsyncResult):
        def __init__(self, task_id: str, app=None) -> None:
            super().__init__(task_id, app)
            self.state = "FAILURE"
            self.result = ValueError("Document processing failed")

    monkeypatch.setattr(
        documents,
        "AsyncResult",
        FailedTask,
    )

    response = client.get(
        "/api/v1/documents/tasks/failed-task"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "FAILURE"
    assert response.json()["result"] == {
        "error": "Document processing failed"
    }
