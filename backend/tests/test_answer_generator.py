
from app.ai.retrieval.answer_generator import generate_answer


def test_answer_generator():
    retrieved_chunks = [
        {
            "document_id": 2,
            "chunk_index": 1,
            "source_type": "document",
            "content": "Processor: Intel Core i7-1365U, 10 cores. Memory: 16 GB DDR5 RAM."
        }
    ]

    result = generate_answer(
        query="What processor does the vendor offer?",
        retrieved_chunks=retrieved_chunks
    )

    print("\nGenerated Answer:")
    print(result["answer"])

    print("\nSources:")
    print(result["sources"])

    assert result["answer"]
    assert len(result["sources"]) > 0

