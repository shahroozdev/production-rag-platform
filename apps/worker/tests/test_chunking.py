
import pytest

from app.services.chunking import chunk_text


def test_empty_text_returns_no_chunks() -> None:
    assert chunk_text("") == []
    assert chunk_text("   \n\n  ") == []


def test_short_text_returns_one_chunk() -> None:
    text = "This is a short document."

    chunks = chunk_text(text)

    assert len(chunks) == 1
    assert chunks[0].content == text
    assert chunks[0].chunk_index == 0
    assert chunks[0].start_char == 0
    assert chunks[0].end_char == len(text)


def test_multiple_paragraphs_are_split() -> None:
    text = (
        "A" * 40
        + "\n\n"
        + "B" * 40
        + "\n\n"
        + "C" * 40
    )

    chunks = chunk_text(
        text,
        chunk_size=90,
        chunk_overlap=10,
    )

    assert len(chunks) > 1
    assert all(len(chunk.content) <= 90 for chunk in chunks)


def test_long_paragraph_is_split() -> None:
    text = "A" * 250

    chunks = chunk_text(
        text,
        chunk_size=100,
        chunk_overlap=20,
    )

    assert len(chunks) == 3
    assert all(len(chunk.content) <= 100 for chunk in chunks)
    assert chunks[0].content == "A" * 100
    assert chunks[1].content[:20] == "A" * 20


def test_chunk_indexes_are_sequential() -> None:
    text = "\n\n".join(["A" * 80, "B" * 80, "C" * 80])

    chunks = chunk_text(
        text,
        chunk_size=100,
        chunk_overlap=10,
    )

    assert [chunk.chunk_index for chunk in chunks] == list(
        range(len(chunks))
    )


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [
        (0, 0),
        (-1, 0),
        (100, 100),
        (100, 101),
        (100, -1),
    ],
)
def test_invalid_chunk_configuration(
    chunk_size: int,
    chunk_overlap: int,
) -> None:
    with pytest.raises(ValueError):
        chunk_text(
            "Some sample text",
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

def test_chunk_content_matches_original_source_offsets() -> None:
    text = (
        "First paragraph contains useful information.\n\n"
        "Second paragraph contains additional information.\n\n"
        "Third paragraph contains more information."
    )

    chunks = chunk_text(
        text,
        chunk_size=75,
        chunk_overlap=15,
    )

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.content == text[chunk.start_char:chunk.end_char]


def test_long_paragraph_overlap_matches_source_positions() -> None:
    text = "A" * 250

    chunks = chunk_text(
        text,
        chunk_size=100,
        chunk_overlap=20,
    )

    for previous, current in zip(chunks, chunks[1:]):
        assert previous.end_char - current.start_char == 20
        assert current.content == text[
            current.start_char:current.end_char
        ]


def test_paragraph_chunks_preserve_source_positions() -> None:
    text = "A" * 40 + "\n\n" + "B" * 40 + "\n\n" + "C" * 40

    chunks = chunk_text(
        text,
        chunk_size=90,
        chunk_overlap=10,
    )

    for chunk in chunks:
        assert chunk.content == text[chunk.start_char:chunk.end_char]


def test_chunk_offsets_are_within_source_boundaries() -> None:
    text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."

    chunks = chunk_text(
        text,
        chunk_size=25,
        chunk_overlap=5,
    )

    for chunk in chunks:
        assert 0 <= chunk.start_char < chunk.end_char <= len(text)

def test_long_paragraph_preserves_sentence_boundaries() -> None:
    text = (
        "First sentence ends here. "
        "Second sentence ends here. "
        "Third sentence ends here."
    )

    chunks = chunk_text(
        text,
        chunk_size=30,
        chunk_overlap=0,
    )

    assert len(chunks) == 3

    assert chunks[0].content == "First sentence ends here."
    assert chunks[1].content == "Second sentence ends here."
    assert chunks[2].content == "Third sentence ends here."
    
def test_sentence_chunks_preserve_overlap() -> None:
    text = (
        "First sentence ends here. "
        "Second sentence ends here. "
        "Third sentence ends here. "
        "Fourth sentence ends here."
    )

    chunks = chunk_text(
        text,
        chunk_size=55,
        chunk_overlap=25,
    )

    assert len(chunks) > 1

    for previous, current in zip(chunks, chunks[1:]):
        overlap = previous.end_char - current.start_char

        assert overlap >= 0