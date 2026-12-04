from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)

from backend.app.services.statement_processing.fingerprint import (
    generate_transaction_fingerprint,
    normalize_description,
)


def create_transaction(description="Paid to College Canteen"):

    return StandardTransaction(
        transaction_date=datetime(2026, 12, 1, 10, 30),
        description=description,
        amount=Decimal("150.00"),
        direction="DEBIT",
        provider="PHONEPE",
    )


def test_fingerprint_is_deterministic():

    account_id = uuid4()
    transaction = create_transaction()

    fingerprint_1 = generate_transaction_fingerprint(
        transaction,
        account_id
    )

    fingerprint_2 = generate_transaction_fingerprint(
        transaction,
        account_id
    )

    assert fingerprint_1 == fingerprint_2


def test_different_accounts_produce_different_fingerprints():

    transaction = create_transaction()

    fingerprint_1 = generate_transaction_fingerprint(
        transaction,
        uuid4()
    )

    fingerprint_2 = generate_transaction_fingerprint(
        transaction,
        uuid4()
    )

    assert fingerprint_1 != fingerprint_2


def test_different_amounts_produce_different_fingerprints():

    account_id = uuid4()

    transaction_1 = create_transaction()

    transaction_2 = create_transaction()
    transaction_2.amount = Decimal("200.00")

    fingerprint_1 = generate_transaction_fingerprint(
        transaction_1,
        account_id
    )

    fingerprint_2 = generate_transaction_fingerprint(
        transaction_2,
        account_id
    )

    assert fingerprint_1 != fingerprint_2


def test_description_normalization():

    description_1 = "  PAID TO   College Canteen "
    description_2 = "paid to college canteen"

    assert normalize_description(
        description_1
    ) == normalize_description(
        description_2
    )


def test_fingerprint_changes_with_direction():

    account_id = uuid4()

    transaction_1 = create_transaction()

    transaction_2 = create_transaction()
    transaction_2.direction = "CREDIT"

    fingerprint_1 = generate_transaction_fingerprint(
        transaction_1,
        account_id
    )

    fingerprint_2 = generate_transaction_fingerprint(
        transaction_2,
        account_id
    )

    assert fingerprint_1 != fingerprint_2