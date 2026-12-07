from unittest.mock import MagicMock

import pytest

from backend.app.db.dependencies import get_db


def test_get_db_creates_and_closes_session(monkeypatch):
    mock_session = MagicMock()

    monkeypatch.setattr(
        "backend.app.db.dependencies.SessionLocal",
        lambda: mock_session
    )

    generator = get_db()

    # Session should be provided through yield.
    db = next(generator)

    assert db is mock_session

    # Complete the generator normally.
    with pytest.raises(StopIteration):
        next(generator)

    # Session must be closed.
    mock_session.close.assert_called_once()

    # No exception occurred, so explicit rollback isn't needed.
    mock_session.rollback.assert_not_called()


def test_get_db_rolls_back_and_closes_on_exception(monkeypatch):
    mock_session = MagicMock()

    monkeypatch.setattr(
        "backend.app.db.dependencies.SessionLocal",
        lambda: mock_session
    )

    generator = get_db()

    db = next(generator)

    assert db is mock_session

    # Simulate an exception during request processing.
    with pytest.raises(RuntimeError):
        generator.throw(RuntimeError("Simulated database error"))

    # Exception must trigger rollback and cleanup.
    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()