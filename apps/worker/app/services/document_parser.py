
import csv
import io
import re
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup
from docx import Document


class DocumentParsingError(Exception):
    """Raised when a document cannot be parsed."""


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".md",
    ".csv",
    ".html",
    ".htm",
}


def normalize_text(text: str) -> str:
    """Normalize extracted text while preserving paragraph boundaries."""
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Normalize horizontal whitespace.
    text = re.sub(r"[ \t]+", " ", text)

    # Keep at most one blank line between paragraphs.
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def parse_pdf(file_bytes: bytes) -> str:
    with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
        pages = [page.get_text("text") for page in pdf]

    return "\n\n".join(pages)


def parse_docx(file_bytes: bytes) -> str:
    document = Document(io.BytesIO(file_bytes))

    paragraphs = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    return "\n\n".join(paragraphs)


def parse_csv(file_bytes: bytes) -> str:
    content = file_bytes.decode("utf-8-sig")
    rows = csv.reader(io.StringIO(content))

    return "\n".join(
        " | ".join(cell.strip() for cell in row)
        for row in rows
    )


def parse_html(file_bytes: bytes) -> str:
    content = file_bytes.decode("utf-8-sig")
    soup = BeautifulSoup(content, "html.parser")

    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    return soup.get_text(separator="\n")


def parse_plain_text(file_bytes: bytes) -> str:
    return file_bytes.decode("utf-8-sig")


def parse_document(file_bytes: bytes, filename: str) -> str:
    """
    Extract text from a supported document.

    Args:
        file_bytes: Original document bytes.
        filename: Original filename, used to identify the format.

    Returns:
        Normalized extracted text.

    Raises:
        DocumentParsingError: If the format is unsupported or parsing fails.
    """
    if not file_bytes:
        raise DocumentParsingError("The uploaded document is empty.")

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise DocumentParsingError(
            f"Unsupported document format: {extension or 'unknown'}"
        )

    parsers = {
        ".pdf": parse_pdf,
        ".docx": parse_docx,
        ".txt": parse_plain_text,
        ".md": parse_plain_text,
        ".csv": parse_csv,
        ".html": parse_html,
        ".htm": parse_html,
    }

    try:
        extracted_text = parsers[extension](file_bytes)
    except Exception as exc:
        raise DocumentParsingError(
            f"Failed to parse document: {filename}"
        ) from exc

    normalized_text = normalize_text(extracted_text)

    if not normalized_text:
        raise DocumentParsingError(
            "No readable text was found in the document."
        )

    return normalized_text
