from app.ai.embeddings.embedding_service import generate_embedding


def test_generate_embedding():
    embedding = generate_embedding(
        "Vendor offers 16 GB RAM and 512 GB SSD."
    )

    assert isinstance(embedding, list)
    assert len(embedding) == 768
    assert len(embedding) > 0