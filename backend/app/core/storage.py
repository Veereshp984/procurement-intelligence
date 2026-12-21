from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

DOCUMENT_STORAGE_DIR = BASE_DIR / "storage" / "documents"

DOCUMENT_STORAGE_DIR.mkdir(parents=True, exist_ok=True)