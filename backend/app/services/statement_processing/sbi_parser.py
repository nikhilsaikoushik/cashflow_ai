import re

from datetime import datetime
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)


class SBIParsingError(Exception):
    pass


# Expected SBI statement columns.
REQUIRED_COLUMNS = {
    "txn date",
    "description",
    "debit",
    "credit",
}


COLUMN_ALIASES = {
    "txn date": "transaction_date",
    "transaction date": "transaction_date",
    "value date": "value_date",
    "description": "description",
    "narration": "description",
    "ref no./cheque no.": "reference",
    "ref no.": "reference",
    "cheque no.": "reference",
    "debit": "debit",
    "credit": "credit",
    "balance": "balance",
}


def normalize_header(header: str) -> str:
    """Normalize SBI column names for consistent mapping."""

    return re.sub(
        r"\s+",
        " ",
        header.strip().casefold()
    )


def parse_sbi_date(value: str) -> datetime:
    """Parse SBI statement dates."""

    value = value.strip()

    supported_formats = (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d/%m/%y",
    )

    for date_format in supported_formats:
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue

    raise SBIParsingError(
        f"Unsupported SBI transaction date: {value}"
    )


def parse_sbi_amount(value: str) -> Decimal | None:
    """Convert an SBI amount field into Decimal."""

    if not value or not value.strip():
        return None

    cleaned = (
        value.strip()
        .replace(",", "")
        .replace("₹", "")
        .replace("INR", "")
        .strip()
    )

    # Handle accounting-style negative values.
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]

    try:
        return Decimal(cleaned)

    except InvalidOperation as error:
        raise SBIParsingError(
            f"Invalid SBI amount: {value}"
        ) from error


def normalize_sbi_row(row: dict[str, str]) -> dict[str, str]:
    """Map raw SBI headers to internal field names."""

    normalized = {}

    for header, value in row.items():

        key = normalize_header(header)

        internal_name = COLUMN_ALIASES.get(key)

        if internal_name:
            normalized[internal_name] = (
                value.strip() if value else ""
            )

    return normalized


def parse_sbi_transaction(
    row: dict[str, str],
) -> StandardTransaction:
    """Convert one SBI transaction row into StandardTransaction."""

    normalized = normalize_sbi_row(row)

    missing_columns = REQUIRED_COLUMNS - {
        normalize_header(header)
        for header in row
    }

    # Support common alternate column names.
    available_fields = set(normalized)

    if "transaction_date" not in available_fields:
        raise SBIParsingError(
            "SBI transaction date column is missing."
        )

    if "description" not in available_fields:
        raise SBIParsingError(
            "SBI description column is missing."
        )

    if "debit" not in available_fields:
        raise SBIParsingError(
            "SBI debit column is missing."
        )

    if "credit" not in available_fields:
        raise SBIParsingError(
            "SBI credit column is missing."
        )

    transaction_date = parse_sbi_date(
        normalized["transaction_date"]
    )

    debit = parse_sbi_amount(
        normalized.get("debit", "")
    )

    credit = parse_sbi_amount(
        normalized.get("credit", "")
    )

    if debit is not None and credit is not None:
        raise SBIParsingError(
            "Both debit and credit amounts are populated."
        )

    if debit is not None:
        amount = debit
        direction = "DEBIT"

    elif credit is not None:
        amount = credit
        direction = "CREDIT"

    else:
        raise SBIParsingError(
            "Transaction has neither debit nor credit amount."
        )

    if amount <= 0:
        raise SBIParsingError(
            "Transaction amount must be greater than zero."
        )

    description = normalized.get("description", "").strip()

    if not description:
        raise SBIParsingError(
            "Transaction description is missing."
        )

    balance = parse_sbi_amount(
        normalized.get("balance", "")
    )

    reference = normalized.get("reference", "").strip()

    try:
        return StandardTransaction(
            transaction_date=transaction_date,
            description=description,
            amount=amount,
            direction=direction,
            provider="SBI",
            bank_transaction_id=reference or None,
            balance=balance,
            currency="INR",
        )

    except (ValueError, ValidationError) as error:
        raise SBIParsingError(
            "Unable to standardize SBI transaction."
        ) from error


def parse_sbi_statement(
    rows: list[dict[str, str]],
) -> list[StandardTransaction]:
    """Parse SBI CSV transaction rows."""

    if not rows:
        raise SBIParsingError(
            "SBI statement contains no transaction rows."
        )

    transactions = []

    for row_number, row in enumerate(rows, start=1):

        try:
            transaction = parse_sbi_transaction(row)
            transactions.append(transaction)

        except SBIParsingError as error:
            raise SBIParsingError(
                f"SBI transaction row {row_number} failed: {error}"
            ) from error

    return transactions
