from collections.abc import Generator

from sqlalchemy.orm import Session

from backend.app.db.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """
    Provide a database session for a single request.

    The session is closed after the request finishes.
    Uncommitted transactions are rolled back.
    """

    db = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()