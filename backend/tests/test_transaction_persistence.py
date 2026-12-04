from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from backend.app.db.database import SessionLocal
from backend.app.db.models import (
    User,
    BankAccount,
    Transaction,
    StatementUpload,
    TransactionSource,
)


def test_transaction_source_persistence():

    session = SessionLocal()
    user_id = None

    try:
        # 1. Create test user
        user = User(
            name="Persistence Test User",
            email=f"persistence_{uuid4().hex}@example.com",
            password_hash="test_hash",
        )

        session.add(user)
        session.flush()

        user_id = user.id

        # 2. Create SBI bank account
        account = BankAccount(
            user_id=user.id,
            bank_name="SBI",
            account_last4="1234",
            account_type="savings",
            currency="INR",
        )

        session.add(account)
        session.flush()

        # 3. Create SBI statement upload
        sbi_statement = StatementUpload(
            user_id=user.id,
            account_id=account.id,
            provider="SBI",
            file_name="sbi_statement.csv",
            file_hash=uuid4().hex,
            file_format="CSV",
            processing_status="COMPLETED",
            total_transactions=1,
            period_start=datetime(2026, 11, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 11, 30, tzinfo=timezone.utc),
        )

        # 4. Create PhonePe statement upload
        # PhonePe statement may not identify the underlying bank account.
        phonepe_statement = StatementUpload(
            user_id=user.id,
            account_id=None,
            provider="PHONEPE",
            file_name="phonepe_statement.pdf",
            file_hash=uuid4().hex,
            file_format="PDF",
            processing_status="COMPLETED",
            total_transactions=1,
            period_start=datetime(2026, 11, 1, tzinfo=timezone.utc),
            period_end=datetime(2026, 11, 30, tzinfo=timezone.utc),
        )

        session.add_all([sbi_statement, phonepe_statement])
        session.flush()

        # 5. Create one canonical transaction
        canonical_transaction = Transaction(
            user_id=user.id,
            account_id=account.id,
            transaction_date=datetime.now(timezone.utc),
            description="Payment to merchant",
            amount=Decimal("500.00"),
            direction="DEBIT",
            transaction_type="EXPENSE",
        )

        session.add(canonical_transaction)
        session.flush()

        # 6. Create two source records for the same transaction.
        # One source comes from SBI.
        sbi_source = TransactionSource(
            transaction_id=canonical_transaction.id,
            statement_id=sbi_statement.id,
            source_account_id=account.id,
            source_row_number=1,
            provider_transaction_id="SBI_TXN_001",
            utr_number="123456789012",
            raw_description="UPI PAYMENT TO MERCHANT",
            source_transaction_date=datetime.now(timezone.utc),
            source_amount=Decimal("500.00"),
            source_direction="DEBIT",
            source_currency="INR",
        )

        # The other source comes from PhonePe.
        phonepe_source = TransactionSource(
            transaction_id=canonical_transaction.id,
            statement_id=phonepe_statement.id,
            source_account_id=None,
            source_row_number=1,
            provider_transaction_id="PHONEPE_TXN_001",
            utr_number="123456789012",
            raw_description="Paid to merchant using PhonePe",
            source_transaction_date=datetime.now(timezone.utc),
            source_amount=Decimal("500.00"),
            source_direction="DEBIT",
            source_currency="INR",
        )

        session.add_all([sbi_source, phonepe_source])
        session.commit()

        # Save IDs before retrieving records.
        transaction_id = canonical_transaction.id
        sbi_source_id = sbi_source.id
        phonepe_source_id = phonepe_source.id

        # 7. Retrieve canonical transaction.
        retrieved_transaction = session.get(
            Transaction,
            transaction_id,
        )

        assert retrieved_transaction is not None
        assert retrieved_transaction.user_id == user_id
        assert retrieved_transaction.amount == Decimal("500.00")

        # 8. Verify both source records exist.
        retrieved_sbi_source = session.get(
            TransactionSource,
            sbi_source_id,
        )

        retrieved_phonepe_source = session.get(
            TransactionSource,
            phonepe_source_id,
        )

        assert retrieved_sbi_source is not None
        assert retrieved_phonepe_source is not None

        # 9. Verify provider-specific identifiers are stored.
        assert retrieved_sbi_source.provider_transaction_id == "SBI_TXN_001"
        assert retrieved_phonepe_source.provider_transaction_id == "PHONEPE_TXN_001"

        # 10. Verify UTR persistence.
        assert retrieved_sbi_source.utr_number == "123456789012"
        assert retrieved_phonepe_source.utr_number == "123456789012"

        # 11. Verify source account information.
        assert retrieved_sbi_source.source_account_id == account.id
        assert retrieved_phonepe_source.source_account_id is None

        # 12. Verify both sources point to the same canonical transaction.
        assert retrieved_sbi_source.transaction_id == transaction_id
        assert retrieved_phonepe_source.transaction_id == transaction_id

        assert (
            retrieved_sbi_source.transaction_id
            == retrieved_phonepe_source.transaction_id
        )

        # 13. Verify the PhonePe statement can exist without a bank account.
        retrieved_phonepe_statement = session.get(
            StatementUpload,
            phonepe_statement.id,
        )

        assert retrieved_phonepe_statement is not None
        assert retrieved_phonepe_statement.account_id is None

    finally:
        session.rollback()

        if user_id is not None:
            test_user = session.get(User, user_id)

            if test_user is not None:
                session.delete(test_user)
                session.commit()

        session.close()
