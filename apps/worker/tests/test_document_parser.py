
import io

import fitz
import pytest
from docx import Document

from app.services.document_parser import (
    DocumentParsingError,
    parse_document,
)


def create_pdf() -> bytes:
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Production RAG Platform PDF test")
    content = pdf.tobytes()
    pdf.close()
    return content


def create_docx() -> bytes:
    document = Document()
    document.add_paragraph("Production RAG Platform DOCX test")

    buffer = io.BytesIO()
    document.save(buffer)

    return buffer.getvalue()


@pytest.mark.parametrize(
    ("filename", "content", "expected"),
    [
        (
            "sample.txt",
            b"Production RAG Platform TXT test",
            "Production RAG Platform TXT test",
        ),
        (
            "sample.md",
            b"# Production RAG Platform\nMarkdown test",
            "# Production RAG Platform\nMarkdown test",
        ),
        (
            "sample.csv",
            b"name,role\nShahrooz,Engineer",
            "name | role\nShahrooz | Engineer",
        ),
        (
            "sample.html",
            b"<html><body><h1>RAG Platform</h1>"
            b"<script>alert('test')</script></body></html>",
            "RAG Platform",
        ),
    ],
)
def test_parse_text_formats(
    filename: str,
    content: bytes,
    expected: str,
) -> None:
    result = parse_document(content, filename)

    assert expected in result
    assert "alert" not in result


def test_parse_pdf() -> None:
    result = parse_document(create_pdf(), "sample.pdf")

    assert "Production RAG Platform PDF test" in result


def test_parse_docx() -> None:
    result = parse_document(create_docx(), "sample.docx")

    assert "Production RAG Platform DOCX test" in result


def test_reject_unsupported_format() -> None:
    with pytest.raises(DocumentParsingError):
        parse_document(b"some content", "sample.exe")


def test_reject_empty_document() -> None:
    with pytest.raises(DocumentParsingError):
        parse_document(b"", "sample.txt")


def test_reject_document_without_readable_text() -> None:
    with pytest.raises(DocumentParsingError):
        parse_document(b"<html><body></body></html>", "empty.html")
