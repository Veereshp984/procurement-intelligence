from app.ai.retrieval.chunker import chunk_text


def test_chunk_text():
    text = "A" * 2500

    chunks = chunk_text(
        text,
        chunk_size=1000,
        chunk_overlap=200
    )

    assert len(chunks) == 3
    assert len(chunks[0]) == 1000
    assert len(chunks[1]) == 1000
    assert len(chunks[2]) == 900


def test_chunk_overlap():
    text = "ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 50

    chunks = chunk_text(
        text,
        chunk_size=100,
        chunk_overlap=20
    )

    assert chunks[0][-20:] == chunks[1][:20]


def test_empty_text():
    assert chunk_text("") == []