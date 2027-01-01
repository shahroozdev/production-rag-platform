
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

def split_long_paragraph(
    paragraph: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[tuple[int, int]]:
    """Split long paragraphs at sentence boundaries with best-effort overlap."""

    sentence_matches = list(
        re.finditer(r".+?(?:[.!?]+(?=\s|$)|$)", paragraph, re.DOTALL)
    )

    sentences = []

    for match in sentence_matches:
        sentence_start = match.start()
        sentence_end = match.end()

        while (
            sentence_start < sentence_end
            and paragraph[sentence_start].isspace()
        ):
            sentence_start += 1

        while (
            sentence_end > sentence_start
            and paragraph[sentence_end - 1].isspace()
        ):
            sentence_end -= 1

        if sentence_start < sentence_end:
            sentences.append((sentence_start, sentence_end))

    # No sentence boundaries: use the original character-based strategy.
    if len(sentences) <= 1:
        step = chunk_size - chunk_overlap
        ranges = []
        position = 0

        while position < len(paragraph):
            end = min(position + chunk_size, len(paragraph))
            ranges.append((position, end))

            if end >= len(paragraph):
                break

            position += step

        return ranges

    ranges = []
    current_sentences = []

    for sentence_start, sentence_end in sentences:
        if not current_sentences:
            current_sentences.append((sentence_start, sentence_end))
            continue

        current_start = current_sentences[0][0]

        if sentence_end - current_start <= chunk_size:
            current_sentences.append((sentence_start, sentence_end))
            continue

        ranges.append(
            (current_sentences[0][0], current_sentences[-1][1])
        )

        # Find the previous complete sentences to carry forward.
        overlap_sentences = []

        if chunk_overlap > 0:
            for previous_sentence in reversed(current_sentences):
                candidate_start = previous_sentence[0]

                if sentence_end - candidate_start > chunk_size:
                    break

                overlap_sentences.insert(0, previous_sentence)

                if sentence_end - candidate_start >= chunk_overlap:
                    break

        current_sentences = overlap_sentences

        # Start a new chunk with the next sentence.
        current_sentences.append((sentence_start, sentence_end))

    if current_sentences:
        ranges.append(
            (current_sentences[0][0], current_sentences[-1][1])
        )

    return ranges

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

            ranges = split_long_paragraph(
                paragraph=paragraph,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )

            for relative_start, relative_end in ranges:
                piece_start = start + relative_start
                piece_end = start + relative_end

                chunks.append(
                    Chunk(
                        content=text[piece_start:piece_end],
                        chunk_index=len(chunks),
                        start_char=piece_start,
                        end_char=piece_end,
                    )
                )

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
