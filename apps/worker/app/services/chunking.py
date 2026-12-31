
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
    """Split text into overlapping chunks with accurate source offsets."""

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

    current_start: int | None = None
    current_end: int | None = None

    def save_chunk() -> None:
        nonlocal current_start, current_end

        if current_start is None or current_end is None:
            return

        content = text[current_start:current_end]

        if content.strip():
            chunks.append(
                Chunk(
                    content=content,
                    chunk_index=len(chunks),
                    start_char=current_start,
                    end_char=current_end,
                )
            )

        current_start = None
        current_end = None

    for paragraph, start, end in paragraphs:

        # Split paragraphs that exceed the maximum chunk size.

        if len(paragraph) > chunk_size:
            save_chunk()

            step = chunk_size - chunk_overlap
            offset = 0

            while offset < len(paragraph):
                piece_start = start + offset
                piece_end = min(piece_start + chunk_size, end)

                chunks.append(
                    Chunk(
                        content=text[piece_start:piece_end],
                        chunk_index=len(chunks),
                        start_char=piece_start,
                        end_char=piece_end,
                    )
                )

                if piece_end >= end:
                    break

                offset += step

            continue


        if current_start is None:
            current_start = start
            current_end = end
            continue

        # Check the actual source span, including paragraph separators.
        if end - current_start > chunk_size:
            previous_end = current_end
            save_chunk()

            # Preserve overlap from the previous source text.
            overlap_start = max(0, previous_end - chunk_overlap)

            # Keep overlap only if the next paragraph still fits.
            if end - overlap_start <= chunk_size:
                current_start = overlap_start
            else:
                current_start = start

        current_end = end

    save_chunk()

    return chunks
