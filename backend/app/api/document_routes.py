
from fastapi import (
    APIRouter,
    File,
    UploadFile,
    HTTPException,
    Depends,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path
from uuid import uuid4

from app.core.database import get_db
from app.core.storage import DOCUMENT_STORAGE_DIR
from app.models.document import Document


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

@router.post("/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    allowed_types = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    }

    max_size = 10 * 1024 * 1024
    uploaded_files = []

    if not files:
        raise HTTPException(
            status_code=400,
            detail="At least one file is required"
        )

    try:
        for file in files:

            if not file.filename:
                raise HTTPException(
                    status_code=400,
                    detail="Filename is required"
                )

            original_filename = Path(file.filename).name
            extension = Path(original_filename).suffix.lower()

            
            if extension not in allowed_types:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported file: {original_filename}"
                )

    
            if file.content_type != allowed_types[extension]:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid content type: {original_filename}"
                )


            unique_filename = f"{uuid4().hex}{extension}"
            file_path = DOCUMENT_STORAGE_DIR / unique_filename

            file_size = 0


            with open(file_path, "wb") as destination:

                while chunk := await file.read(1024 * 1024):

                    file_size += len(chunk)

                    if file_size > max_size:
                        raise HTTPException(
                            status_code=413,
                            detail=f"{original_filename} exceeds 10 MB"
                        )

                    destination.write(chunk)


            document = Document(
                filename=original_filename,
                file_path=str(file_path),
                file_type=extension.lstrip("."),
                file_size=file_size,
                status="uploaded"
            )

            db.add(document)

            uploaded_files.append({
                "document": document,
                "file_path": file_path
            })

        db.commit()

        for item in uploaded_files:
            db.refresh(item["document"])

        return {
            "message": "Documents uploaded successfully",
            "total": len(uploaded_files),
            "documents": [
                {
                    "id": item["document"].id,
                    "filename": item["document"].filename,
                    "file_type": item["document"].file_type,
                    "file_size": item["document"].file_size,
                    "status": item["document"].status
                }
                for item in uploaded_files
            ]
        }

    except HTTPException:
        db.rollback()

        for item in uploaded_files:
            item["file_path"].unlink(missing_ok=True)

        raise

    except Exception:
        db.rollback()

        for item in uploaded_files:
            item["file_path"].unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Document upload failed"
        )

    finally:
        for file in files:
            await file.close()

@router.get("/")
def get_documents(
    db: Session = Depends(get_db)
):
    documents = db.query(Document).all()

    return {
        "total": len(documents),
        "documents": [
            {
                "id": document.id,
                "filename": document.filename,
                "file_type": document.file_type,
                "file_size": document.file_size,
                "status": document.status,
                "uploaded_at": document.uploaded_at
            }
            for document in documents
        ]
    }


@router.get("/{document_id}")
def get_document_by_id(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return {
        "id": document.id,
        "filename": document.filename,
        "file_path": document.file_path,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "status": document.status,
        "extracted_text": document.extracted_text,
        "uploaded_at": document.uploaded_at
    }



@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = Path(document.file_path)

    db.delete(document)
    db.commit()

    file_path.unlink(missing_ok=True)

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }
    
    

@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = Path(document.file_path)

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="File not found in storage"
        )

    return FileResponse(
        path=file_path,
        filename=document.filename
    )
    
    

@router.get("/{document_id}/status")
def get_document_status(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return {
        "document_id": document.id,
        "filename": document.filename,
        "status": document.status
    }


