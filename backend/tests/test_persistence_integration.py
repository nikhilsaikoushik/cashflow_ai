from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import func, select

from backend.app.db.database import SessionLocal
from backend.app.db.models import (
    User,
    BankAccount,
    StatementUpload,
    Transaction,
    TransactionSource,
)

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)

from backend.app.services.statement_processing.persistence import (
    persist_statement_transactions,
)

from backend.app.services.statement_processing.duplicate_detector import (
    MatchStatus,
)


def create_user(session):
    user = User(
        name="Integration Test User",
        email=f"{uuid4().hex}@example.com",
        password_hash="test_hash",
    )

    session.add(user)
    session.flush()

    return user


def create_account(session, user_id):
    account = BankAccount(
        user_id=user_id,
        bank_name="SBI",
        account_last4="1234",
        account_type="savings",
        currency="INR",
    )

    session.add(account)
    session.flush()

    return account


def create_statement(
    session,
    user_id,
    provider,
    account_id=None,
):
    statement = StatementUpload(
        user_id=user_id,
        account_id=account_id,
        provider=provider,
        file_name=f"{provider.lower()}_statement.pdf",
        file_hash=uuid4().hex,
        file_format="PDF",
        period_start=date(2026, 11, 1),
        period_end=date(2026, 11, 30),
    )

    session.add(statement)
    session.flush()

    return statement


def create_transaction(
    provider,
    amount="500.00",
    transaction_id="TXN001",
    utr="123456789012",
):
    return StandardTransaction(
        transaction_date=datetime(
            2026, 11, 5, 12, 30,
            tzinfo=timezone.utc,
        ),
        description="Payment to merchant",
        amount=Decimal(amount),
        direction="DEBIT",
        transaction_type="EXPENSE",
        provider=provider,
        bank_transaction_id=transaction_id,
        utr_number=utr,
        currency="INR",
    )


def count_records(session, model):
    return session.scalar(
        select(func.count()).select_from(model)
    )


def test_first_sbi_upload_creates_transaction():

    session = SessionLocal()

    try:
        user = create_user(session)
        account = create_account(session, user.id)

        statement = create_statement(
            session,
            user.id,
            "SBI",
            account.id,
        )

        incoming = create_transaction("SBI")

        result = persist_statement_transactions(
            session,
            user.id,
            statement.id,
            [incoming],
        )

        assert result.created == 1
        assert result.matched == 0
        assert result.sources_created == 1

        assert count_records(session, Transaction) == 1
        assert count_records(session, TransactionSource) == 1

    finally:
        session.rollback()
        session.close()


def test_reupload_does_not_create_duplicate():

    session = SessionLocal()

    try:
        user = create_user(session)
        account = create_account(session, user.id)

        first_statement = create_statement(
            session, user.id, "SBI", account.id
        )

        incoming = create_transaction("SBI")

        persist_statement_transactions(
            session,
            user.id,
            first_statement.id,
            [incoming],
        )

        second_statement = create_statement(
            session, user.id, "SBI", account.id
        )

        result = persist_statement_transactions(
            session,
            user.id,
            second_statement.id,
            [incoming],
        )

        assert result.created == 0
        assert result.matched == 1
        assert result.sources_created == 1

        assert count_records(session, Transaction) == 1
        assert count_records(session, TransactionSource) == 2

    finally:
        session.rollback()
        session.close()


def test_phonepe_utr_matches_sbi_transaction():

    session = SessionLocal()

    try:
        user = create_user(session)
        account = create_account(session, user.id)

        sbi_statement = create_statement(
            session, user.id, "SBI", account.id
        )

        sbi_transaction = create_transaction("SBI")

        persist_statement_transactions(
            session,
            user.id,
            sbi_statement.id,
            [sbi_transaction],
        )

        canonical_transaction_id = session.scalar(
            select(Transaction.id)
        )

        phonepe_statement = create_statement(
            session, user.id, "PHONEPE"
        )

        phonepe_transaction = create_transaction(
            provider="PHONEPE",
            transaction_id="PHONEPE001",
        )

        result = persist_statement_transactions(
            session,
            user.id,
            phonepe_statement.id,
            [phonepe_transaction],
        )

        phonepe_source = session.scalar(
            select(TransactionSource).where(
                TransactionSource.statement_id
                == phonepe_statement.id
            )
        )

        assert result.created == 0
        assert result.matched == 1

        assert phonepe_source is not None
        assert phonepe_source.transaction_id == canonical_transaction_id
        assert phonepe_source.source_account_id is None

        assert count_records(session, Transaction) == 1
        assert count_records(session, TransactionSource) == 2

    finally:
        session.rollback()
        session.close()


def test_phonepe_transaction_without_bank_account():

    session = SessionLocal()

    try:
        user = create_user(session)

        statement = create_statement(
            session,
            user.id,
            "PHONEPE",
        )

        incoming = create_transaction(
            provider="PHONEPE",
        )

        result = persist_statement_transactions(
            session,
            user.id,
            statement.id,
            [incoming],
        )

        transaction = session.scalar(
            select(Transaction)
        )

        source = session.scalar(
            select(TransactionSource)
        )

        assert result.created == 1
        assert transaction.account_id is None
        assert source.source_account_id is None

    finally:
        session.rollback()
        session.close()


def test_conflicting_transaction_requires_review():

    session = SessionLocal()

    try:
        user = create_user(session)
        account = create_account(session, user.id)

        first_statement = create_statement(
            session, user.id, "SBI", account.id
        )

        original = create_transaction("SBI")

        persist_statement_transactions(
            session,
            user.id,
            first_statement.id,
            [original],
        )

        second_statement = create_statement(
            session, user.id, "SBI", account.id
        )

        conflicting = create_transaction(
            provider="SBI",
            amount="600.00",
        )

        result = persist_statement_transactions(
            session,
            user.id,
            second_statement.id,
            [conflicting],
        )

        assert result.created == 0
        assert result.matched == 0
        assert result.review_required == 1
        assert result.sources_created == 1

        assert result.results[0].status == (
            MatchStatus.INTEGRITY_CONFLICT
        )

       
        assert count_records(session, Transaction) == 1
        assert count_records(session, TransactionSource) == 2
    
        pending_source = (
            session.query(TransactionSource)
            .filter(
                TransactionSource.statement_id == second_statement.id
            )
            .one()
        )

        assert pending_source.transaction_id is None
        assert pending_source.resolution_status == "PENDING_REVIEW"
        assert pending_source.match_status == "INTEGRITY_CONFLICT"
        assert pending_source.match_explanation
        third_statement = create_statement(
            session, user.id, "SBI", account.id
        )

        reupload_result = persist_statement_transactions(
            session,
            user.id,
            third_statement.id,
            [conflicting],
        )

        assert reupload_result.created == 0
        assert reupload_result.matched == 0
        assert reupload_result.review_required == 1
        assert reupload_result.sources_created == 0

        assert count_records(session, Transaction) == 1
        assert count_records(session, TransactionSource) == 2
    finally:
        session.rollback()
        session.close()