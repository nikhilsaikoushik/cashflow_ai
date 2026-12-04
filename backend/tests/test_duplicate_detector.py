from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)

from backend.app.services.statement_processing.duplicate_detector import (
    detect_duplicate,
    MatchStatus,
    MatchMethod,
)


def create_transaction(
    provider="PHONEPE",
    transaction_id="TXN001",
    utr="UTR123456",
    amount="500.00",
    direction="DEBIT",
):
    return StandardTransaction(
        transaction_date=datetime(2026, 12, 1, 10, 30),
        description="Paid to College Canteen",
        amount=Decimal(amount),
        direction=direction,
        provider=provider,
        bank_transaction_id=transaction_id,
        utr_number=utr,
    )


def create_existing_transaction(
    provider="PHONEPE",
    transaction_id="TXN001",
    utr="UTR123456",
    amount="500.00",
    direction="DEBIT",
    fingerprint=None,
):
    return {
        "id": uuid4(),
        "provider": provider,
        "bank_transaction_id": transaction_id,
        "utr_number": utr,
        "amount": Decimal(amount),
        "direction": direction,
        "fingerprint": fingerprint,
    }


def test_exact_match_using_provider_transaction_id():

    incoming = create_transaction()

    existing = create_existing_transaction()

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.EXACT_MATCH
    assert result.method == MatchMethod.PROVIDER_TRANSACTION_ID
    assert result.existing_transaction_id == existing["id"]


def test_strong_match_using_utr_across_providers():

    incoming = create_transaction(
        provider="PHONEPE",
        transaction_id="PHONEPE001",
    )

    existing = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.STRONG_MATCH
    assert result.method == MatchMethod.UTR
    assert result.existing_transaction_id == existing["id"]


def test_possible_match_using_fingerprint():

    incoming = create_transaction(
        transaction_id=None,
        utr=None,
    )

    existing = create_existing_transaction(
        transaction_id=None,
        utr=None,
        fingerprint="abc123",
    )

    result = detect_duplicate(
        incoming,
        [existing],
        incoming_fingerprint="abc123",
    )

    assert result.status == MatchStatus.POSSIBLE_MATCH
    assert result.method == MatchMethod.FINGERPRINT


def test_no_match():

    incoming = create_transaction()

    existing = create_existing_transaction(
        transaction_id="DIFFERENT001",
        utr="DIFFERENTUTR",
        amount="900.00",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.NO_MATCH
    assert result.method == MatchMethod.NONE
    assert result.existing_transaction_id is None


def test_same_transaction_id_with_different_amount():

    incoming = create_transaction(amount="500.00")

    existing = create_existing_transaction(
        amount="700.00",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT
    assert result.existing_transaction_id is None


def test_same_utr_with_different_amount():

    incoming = create_transaction(amount="500.00")

    existing = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
        amount="700.00",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT
    assert result.existing_transaction_id is None


def test_same_transaction_id_from_different_provider():

    incoming = create_transaction(
        provider="PHONEPE",
        transaction_id="TXN001",
        utr=None,
    )

    existing = create_existing_transaction(
        provider="SBI",
        transaction_id="TXN001",
        utr=None,
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.NO_MATCH


def test_same_utr_with_different_direction():

    incoming = create_transaction(
        direction="DEBIT",
    )

    existing = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
        direction="CREDIT",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT
    assert result.existing_transaction_id is None

def test_same_utr_matching_multiple_transactions_is_ambiguous():

    incoming = create_transaction(
        transaction_id=None,
    )

    existing_1 = create_existing_transaction(
        transaction_id="SBI001",
    )

    existing_2 = create_existing_transaction(
        transaction_id="HDFC001",
    )

    result = detect_duplicate(
        incoming,
        [existing_1, existing_2],
    )

    assert result.status == MatchStatus.AMBIGUOUS_MATCH
    assert result.method == MatchMethod.MULTIPLE
    assert result.existing_transaction_id is None


def test_transaction_id_and_utr_point_to_different_records():

    incoming = create_transaction()

    existing_1 = create_existing_transaction(
        provider="PHONEPE",
        transaction_id="TXN001",
        utr="DIFFERENT_UTR",
    )

    existing_2 = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
        utr="UTR123456",
    )

    result = detect_duplicate(
        incoming,
        [existing_1, existing_2],
    )

    assert result.status == MatchStatus.AMBIGUOUS_MATCH
    assert result.existing_transaction_id is None


def test_multiple_fingerprint_candidates_are_ambiguous():

    incoming = create_transaction(
        transaction_id=None,
        utr=None,
    )

    existing_1 = create_existing_transaction(
        transaction_id=None,
        utr=None,
        fingerprint="abc123",
    )

    existing_2 = create_existing_transaction(
        transaction_id=None,
        utr=None,
        fingerprint="abc123",
    )

    result = detect_duplicate(
        incoming,
        [existing_1, existing_2],
        incoming_fingerprint="abc123",
    )

    assert result.status == MatchStatus.AMBIGUOUS_MATCH
    assert result.method == MatchMethod.FINGERPRINT
    assert result.existing_transaction_id is None

def test_same_transaction_id_with_different_direction_is_conflict():

    incoming = create_transaction(
        direction="DEBIT",
    )

    existing = create_existing_transaction(
        direction="CREDIT",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT


def test_same_utr_with_different_direction_is_conflict():

    incoming = create_transaction(
        transaction_id=None,
        direction="DEBIT",
    )

    existing = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
        direction="CREDIT",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT


def test_conflicting_identifiers_return_integrity_conflict():

    incoming = create_transaction()

    existing_1 = create_existing_transaction(
        provider="PHONEPE",
        transaction_id="TXN001",
        utr="DIFFERENT_UTR",
        amount="700.00",
    )

    existing_2 = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
        utr="UTR123456",
        amount="500.00",
    )

    result = detect_duplicate(
        incoming,
        [existing_1, existing_2],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT
    assert result.existing_transaction_id is None

def test_same_identifier_with_different_amount_returns_conflict_method():

    incoming = create_transaction(
        amount="500.00",
        utr=None,
    )

    existing = create_existing_transaction(
        amount="700.00",
        utr=None,
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT
    assert result.method == MatchMethod.PROVIDER_TRANSACTION_ID


def test_same_utr_with_different_amount_returns_conflict_method():

    incoming = create_transaction(
        transaction_id=None,
        amount="500.00",
    )

    existing = create_existing_transaction(
        provider="SBI",
        transaction_id="SBI001",
        amount="700.00",
    )

    result = detect_duplicate(
        incoming,
        [existing],
    )

    assert result.status == MatchStatus.INTEGRITY_CONFLICT
    assert result.method == MatchMethod.UTR