import os
from pathlib import Path
from collections import Counter
from decimal import Decimal

from backend.app.services.statement_processing.pdf_extractor import (
    extract_pdf_text,
)

from backend.app.services.statement_processing.provider_detector import (
    detect_statement_provider,
)

from backend.app.services.statement_processing.phonepe_parser import (
    parse_phonepe_statement,
)


def test_real_phonepe_statement():

    pdf_path = os.getenv("PHONEPE_TEST_PDF")

    assert pdf_path, "Set PHONEPE_TEST_PDF before running this test."

    path = Path(pdf_path)

    assert path.exists(), f"PDF not found: {path}"

    # 1. Extract PDF text
    pdf_content = path.read_bytes()

    extraction = extract_pdf_text(pdf_content)

    assert extraction.page_count == 21

    # 2. Detect provider
    detection = detect_statement_provider(
        extraction.full_text
    )

    assert detection.provider == "PHONEPE"
    assert detection.is_confident is True

    # 3. Parse transactions
    transactions = parse_phonepe_statement(
        extraction.full_text
    )

    # 4. Verify transaction count
    assert len(transactions) == 161

    # 5. Verify debit and credit counts
    directions = Counter(
        transaction.direction
        for transaction in transactions
    )

    assert directions["DEBIT"] == 137
    assert directions["CREDIT"] == 24

    # 6. Verify transaction IDs and UTRs
    transaction_ids = [
        transaction.bank_transaction_id
        for transaction in transactions
    ]

    utr_numbers = [
        transaction.utr_number
        for transaction in transactions
    ]

    assert all(transaction_ids)
    assert all(utr_numbers)

    assert len(set(transaction_ids)) == 161
    assert len(set(utr_numbers)) == 161

    # 7. Verify amounts
    assert all(
        isinstance(transaction.amount, Decimal)
        for transaction in transactions
    )

    assert all(
        transaction.amount > 0
        for transaction in transactions
    )

    # 8. Verify provider consistency
    assert all(
        transaction.provider == "PHONEPE"
        for transaction in transactions
    )

    print("\nPhonePe integration verification successful!")
    print(f"Pages: {extraction.page_count}")
    print(f"Transactions: {len(transactions)}")
    print(f"Debits: {directions['DEBIT']}")
    print(f"Credits: {directions['CREDIT']}")