from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from backend.app.main import app
from backend.app.db.dependencies import get_db


def test_database_health_success():
    mock_session = MagicMock()

    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        client = TestClient(app)

        response = client.get("/health/db")

        assert response.status_code == 200
        assert response.json() == {
            "status": "healthy",
            "database": "connected"
        }

        mock_session.execute.assert_called_once()

    finally:
        app.dependency_overrides.clear()


def test_database_health_failure():
    mock_session = MagicMock()

    mock_session.execute.side_effect = SQLAlchemyError(
        "Database connection failed"
    )

    app.dependency_overrides[get_db] = lambda: mock_session

    try:
        client = TestClient(app)

        response = client.get("/health/db")

        assert response.status_code == 503
        assert response.json() == {
            "detail": "Database is unavailable"
        }

    finally:
        app.dependency_overrides.clear()