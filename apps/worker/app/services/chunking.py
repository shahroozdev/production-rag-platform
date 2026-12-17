
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    content: str
    chunk_index: int
    start_char: int
    end_char: int


def split_into_paragraphs(text: str) -> list[tuple[str, int, int]]:
    """Split text into paragraphs while preserving source positions."""
    paragraphs = []

    for match in re.finditer(
        r"\S(?:.*?\S)?(?=\n\s*\n|\Z)",
        text,
        re.DOTALL,
    ):
        content = match.group().strip()

        if content:
            paragraphs.append(
                (content, match.start(), match.end())
            )

    return paragraphs


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[Chunk]:
    """Split text into overlapping, paragraph-aware chunks."""

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative and smaller than chunk_size."
        )

    paragraphs = split_into_paragraphs(text)
    chunks: list[Chunk] = []

    current_parts: list[str] = []
    current_start: int | None = None
    current_end: int | None = None

    def save_chunk() -> None:
        nonlocal current_parts, current_start, current_end

        if not current_parts or current_start is None or current_end is None:
            return

        chunks.append(
            Chunk(
                content="\n\n".join(current_parts),
                chunk_index=len(chunks),
                start_char=current_start,
                end_char=current_end,
            )
        )

        current_parts = []
        current_start = None
        current_end = None

    for paragraph, start, end in paragraphs:

        if len(paragraph) > chunk_size:
            save_chunk()

            step = chunk_size - chunk_overlap

            for offset in range(0, len(paragraph), step):
                piece = paragraph[offset:offset + chunk_size]

                chunks.append(
                    Chunk(
                        content=piece,
                        chunk_index=len(chunks),
                        start_char=start + offset,
                        end_char=start + offset + len(piece),
                    )
                )

            continue

        candidate = "\n\n".join(current_parts + [paragraph])

        if len(candidate) > chunk_size and current_parts:
            save_chunk()

            previous = chunks[-1]
            overlap = (
                previous.content[-chunk_overlap:]
                if chunk_overlap
                else ""
            )

            if overlap:
                current_parts = [overlap]
                current_start = max(
                    0,
                    previous.end_char - len(overlap),
                )
                current_end = previous.end_char

        if current_start is None:
            current_start = start

        current_parts.append(paragraph)
        current_end = end

    save_chunk()

    return chunks
