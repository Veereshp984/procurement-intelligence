
from app.core.database import SessionLocal
from app.models.document import Document
from app.ai.extraction.text_extractor import extract_document_text


db = SessionLocal()

try:
    document = db.query(Document).filter(Document.id == 1).first()

    if not document:
        print("Document not found")
    else:
        pages = extract_document_text(document.file_path)

        print(f"Document: {document.original_filename}")
        print(f"Total pages extracted: {len(pages)}")

        for page in pages:
            print(f"\n--- Page {page['page_number']} ---")
            print(page["text"][:1500])

finally:
    db.close()
