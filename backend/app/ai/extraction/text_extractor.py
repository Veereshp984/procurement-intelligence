from pathlib import Path

import pymupdf
from docx import Document

def extract_pdf_text(file_path:str):
    extracted_pages = []
    with pymupdf.open(file_path) as pdf:
        for page_number, page in enumerate(pdf,start=1):
            text =page.get_text("text").strip()
            
            if text:
                extracted_pages.append({
                    "page_number":page_number,
                    "text":text
                })
                
    return extracted_pages



def extract_docx_text(file_path: str):
    document = Document(file_path)

    content = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            content.append(text)
            
    for table_index, table in enumerate(document.tables, start=1):
        content.append(f"\n[TABLE {table_index}]")

        for row in table.rows:
            cells = [
                cell.text.strip().replace("\n", " ")
                for cell in row.cells
            ]

            content.append(" | ".join(cells))

    full_text = "\n".join(content)

    if not full_text.strip():
        return []

    return [{
        "page_number": None,
        "text": full_text
    }]


  
def extract_document_text(file_path:str):
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError("Document not found")
    
    extension = path.suffix.lower()
    
    if extension == ".pdf":
        return extract_pdf_text(str(path))

    if extension == ".docx":
        return extract_docx_text(str(path))
    
    raise ValueError("Unsupported document format")