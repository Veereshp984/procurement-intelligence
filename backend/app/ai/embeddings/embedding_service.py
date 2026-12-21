import ollama


MODEL_NAME = "nomic-embed-text"


def generate_embedding(text: str) -> list[float]:
    if not text.strip():
        raise ValueError("Text cannot be empty")

    response = ollama.embed(
        model=MODEL_NAME,
        input=text
    )

    embedding = response["embeddings"][0]

    return embedding