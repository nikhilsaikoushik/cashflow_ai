from datetime import date
from uuid import uuid4

import pytest

from backend.app.db.database import SessionLocal

from backend.app.db.models import (
    User,
    BankAccount,
    StatementUpload,
)

from backend.app.services.statement_processing.persistence import (
    validate_statement_ownership,
    StatementNotFoundError,
    BankAccountOwnershipError,
)


def create_test_user(session):
    user = User(
        name="Persistence Test User",
        email=f"{uuid4().hex}@example.com",
        password_hash="test_hash",
    )

    session.add(user)
    session.flush()

    return user


def create_test_statement(
    session,
    user_id,
    account_id=None,
    provider="PHONEPE",
):
    statement = StatementUpload(
        user_id=user_id,
        account_id=account_id,
        provider=provider,
        file_name="test_statement.pdf",
        file_hash=uuid4().hex,
        file_format="PDF",
        period_start=date(2026, 11, 1),
        period_end=date(2026, 11, 30),
    )

    session.add(statement)
    session.flush()

    return statement


def test_valid_statement_ownership():

    session = SessionLocal()

    try:
        user = create_test_user(session)

        account = BankAccount(
            user_id=user.id,
            bank_name="SBI",
            account_last4="1234",
        )

        session.add(account)
        session.flush()

        statement = create_test_statement(
            session,
            user.id,
            account.id,
            "SBI",
        )

        result = validate_statement_ownership(
            session,
            user.id,
            statement.id,
        )

        assert result.id == statement.id

    finally:
        session.rollback()
        session.close()


def test_phonepe_statement_without_bank_account():

    session = SessionLocal()

    try:
        user = create_test_user(session)

        statement = create_test_statement(
            session,
            user.id,
            account_id=None,
            provider="PHONEPE",
        )

        result = validate_statement_ownership(
            session,
            user.id,
            statement.id,
        )

        assert result.id == statement.id
        assert result.account_id is None

    finally:
        session.rollback()
        session.close()


def test_statement_not_accessible_to_another_user():

    session = SessionLocal()

    try:
        owner = create_test_user(session)
        another_user = create_test_user(session)

        statement = create_test_statement(
            session,
            owner.id,
        )

        with pytest.raises(StatementNotFoundError):
            validate_statement_ownership(
                session,
                another_user.id,
                statement.id,
            )

    finally:
        session.rollback()
        session.close()


def test_statement_cannot_reference_another_users_account():

    session = SessionLocal()

    try:
        statement_owner = create_test_user(session)
        account_owner = create_test_user(session)

        account = BankAccount(
            user_id=account_owner.id,
            bank_name="HDFC",
            account_last4="5678",
        )

        session.add(account)
        session.flush()

        statement = create_test_statement(
            session,
            statement_owner.id,
            account.id,
            "HDFC",
        )

        with pytest.raises(BankAccountOwnershipError):
            validate_statement_ownership(
                session,
                statement_owner.id,
                statement.id,
            )

    finally:
        session.rollback()
        session.close()