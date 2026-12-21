from app.core.database import SessionLocal
from app.services.normalization_service import (
    normalize_and_save_document_data
)


def test_normalization_persistence():
    db = SessionLocal()

    try:
        document_id = 4

        result = normalize_and_save_document_data(
            db=db,
            document_id=document_id
        )

        print("\nNormalization Persistence Result:")
        print(result)

    except Exception as error:
        print("Error:", error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    test_normalization_persistence()