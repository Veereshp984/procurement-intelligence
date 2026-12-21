def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[str]:

    if not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Invalid chunk overlap")

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == text_length:
            break

        start = end - chunk_overlap

    return chunks



def chunk_document_pages(
    extracted_pages: list[dict],
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[dict]:

    chunks = []
    chunk_index = 0

    for page in extracted_pages:
        page_number = page["page_number"]
        page_text = page["text"]

        page_chunks = chunk_text(
            text=page_text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        for content in page_chunks:
            chunks.append({
                "chunk_index": chunk_index,
                "content": content,
                "page_start": page_number,
                "page_end": page_number
            })

            chunk_index += 1

    return chunks
