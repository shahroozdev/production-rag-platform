
from unittest.mock import Mock

from app.tasks import documents as document_tasks

import pytest

def test_process_document_completes_successfully(monkeypatch):
    document = {
        "id": "document-123",
        "organization_id": "organization-123",
        "filename": "sample.txt",
        "storage_path": "sample/path/sample.txt",
    }

    chunks = [Mock(), Mock()]

    status_updates = []

    monkeypatch.setattr(
        document_tasks,
        "get_document",
        lambda document_id: document,
    )

    monkeypatch.setattr(
        document_tasks,
        "update_document_status",
        lambda document_id, status, error_message=None: (
            status_updates.append((status, error_message))
        ),
    )

    monkeypatch.setattr(
        document_tasks,
        "download_document",
        lambda storage_path: b"Sample document content",
    )

    monkeypatch.setattr(
        document_tasks,
        "ingest_document",
        lambda **kwargs: chunks,
    )

    monkeypatch.setattr(
        document_tasks,
        "save_document_chunks",
        lambda **kwargs: len(chunks),
    )

    result = document_tasks.process_document.run("document-123")

    assert result == {
        "document_id": "document-123",
        "status": "indexed",
        "chunks_saved": 2,
    }

    assert status_updates == [
        ("processing", None),
        ("indexed", None),
    ]

def test_process_document_retries_on_failure(monkeypatch):
    document = {
        "id": "document-123",
        "organization_id": "organization-123",
        "filename": "sample.txt",
        "storage_path": "sample/path/sample.txt",
    }

    monkeypatch.setattr(
        document_tasks,
        "get_document",
        lambda document_id: document,
    )

    status_updates = []

    monkeypatch.setattr(
        document_tasks,
        "update_document_status",
        lambda document_id, status, error_message=None: (
            status_updates.append((status, error_message))
        ),
    )

    monkeypatch.setattr(
        document_tasks,
        "download_document",
        lambda storage_path: (_ for _ in ()).throw(
            RuntimeError("Storage temporarily unavailable")
        ),
    )

    retry_mock = Mock(side_effect=RuntimeError("Retry scheduled"))

    monkeypatch.setattr(
        document_tasks.process_document,
        "retry",
        retry_mock,
    )

    with pytest.raises(RuntimeError, match="Retry scheduled"):
        document_tasks.process_document.run("document-123")

    retry_mock.assert_called_once()

    assert status_updates[0] == ("processing", None)
    assert status_updates[1][0] == "processing"
    assert status_updates[1][1] == "Storage temporarily unavailable"


def test_process_document_marks_failed_after_final_retry(monkeypatch):
    document = {
        "id": "document-123",
        "organization_id": "organization-123",
        "filename": "sample.txt",
        "storage_path": "sample/path/sample.txt",
    }

    status_updates = []

    monkeypatch.setattr(
        document_tasks,
        "get_document",
        lambda document_id: document,
    )

    monkeypatch.setattr(
        document_tasks,
        "update_document_status",
        lambda document_id, status, error_message=None: (
            status_updates.append((status, error_message))
        ),
    )

    monkeypatch.setattr(
        document_tasks,
        "download_document",
        lambda storage_path: (_ for _ in ()).throw(
            RuntimeError("Permanent storage failure")
        ),
    )

    task = document_tasks.process_document
    task.push_request(retries=3)

    try:
        with pytest.raises(
            RuntimeError,
            match="Permanent storage failure",
        ):
            task.run("document-123")
    finally:
        task.pop_request()

    assert status_updates[-1] == (
        "failed",
        "Permanent storage failure",
    )
