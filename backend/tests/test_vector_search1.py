from app.core.database import SessionLocal
from app.ai.retrieval.vector_search import search_similar_chunks


db = SessionLocal()

try:
    results = search_similar_chunks(
        db=db,
        session_id=8,
        query="What is the minimum RAM required?",
        top_k=5
    )

    for result in results:
        print("\n----------------------------")
        print("Source:", result["source_type"])
        print("Document ID:", result["document_id"])
        print("Requirement ID:", result["requirement_id"])
        print("Content:", result["content"])
        print("Distance:", result["distance"])

finally:
    db.close()