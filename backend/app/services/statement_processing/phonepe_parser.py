import re

from datetime import datetime
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)


class PhonePeParsingError(Exception):
    pass


# Transaction date identifies the beginning of each transaction block.
DATE_PATTERN = re.compile(
    r"^[A-Z][a-z]{2}\s+\d{1,2},\s+\d{4}$"
)

TIME_PATTERN = re.compile(
    r"^\d{1,2}:\d{2}\s+[AP]M$",
    re.IGNORECASE,
)

AMOUNT_PATTERN = re.compile(
    r"^₹\s*([\d,]+(?:\.\d{1,2})?)$"
)

TRANSACTION_ID_PATTERN = re.compile(
    r"^Transaction ID\s+([A-Za-z0-9]+)$",
    re.IGNORECASE,
)

UTR_PATTERN = re.compile(
    r"^UTR No\.\s*([A-Za-z0-9]+)$",
    re.IGNORECASE,
)

DIRECTION_PATTERN = re.compile(
    r"^(DEBIT|CREDIT)$",
    re.IGNORECASE,
)


def extract_description(line: str) -> str:

    prefixes = (
        "Paid to ",
        "Payment to ",
        "Received from ",
    )

    for prefix in prefixes:
        if line.casefold().startswith(prefix.casefold()):
            description = line[len(prefix):].strip()

            if description:
                return description

    raise PhonePeParsingError(
        f"Unrecognized transaction description: {line}"
    )


def parse_transaction_block(
    lines: list[str],
) -> StandardTransaction:

    date_text = None
    time_text = None
    direction = None
    amount = None
    description = None
    transaction_id = None
    utr_number = None

    for line in lines:

        line = line.strip()

        if not line:
            continue

        if DATE_PATTERN.fullmatch(line):
            date_text = line
            continue

        if TIME_PATTERN.fullmatch(line):
            time_text = line
            continue

        direction_match = DIRECTION_PATTERN.fullmatch(line)

        if direction_match:
            direction = direction_match.group(1).upper()
            continue

        amount_match = AMOUNT_PATTERN.fullmatch(line)

        if amount_match:
            amount = Decimal(
                amount_match.group(1).replace(",", "")
            )
            continue

        id_match = TRANSACTION_ID_PATTERN.fullmatch(line)

        if id_match:
            transaction_id = id_match.group(1)
            continue

        utr_match = UTR_PATTERN.fullmatch(line)

        if utr_match:
            utr_number = utr_match.group(1)
            continue

        if line.startswith(
            ("Paid to ", "Payment to ", "Received from ")
        ):
            description = extract_description(line)

    # Validate mandatory fields.
    required_fields = {
        "date": date_text,
        "time": time_text,
        "direction": direction,
        "amount": amount,
        "description": description,
        "transaction ID": transaction_id,
        "UTR": utr_number,
    }

    missing_fields = [
        field
        for field, value in required_fields.items()
        if value is None
    ]

    if missing_fields:
        raise PhonePeParsingError(
            "Missing transaction fields: "
            + ", ".join(missing_fields)
        )

    try:

        transaction_datetime = datetime.strptime(
            f"{date_text} {time_text}",
            "%b %d, %Y %I:%M %p",
        )

        return StandardTransaction(
            transaction_date=transaction_datetime,
            description=description,
            amount=amount,
            direction=direction,
            provider="PHONEPE",
            bank_transaction_id=transaction_id,
            utr_number=utr_number,
            currency="INR",
        )

    except (ValueError, InvalidOperation, ValidationError) as error:

        raise PhonePeParsingError(
            "Unable to standardize PhonePe transaction."
        ) from error


def parse_phonepe_statement(
    text: str,
) -> list[StandardTransaction]:

    if not text or not text.strip():
        raise PhonePeParsingError(
            "Statement text is empty."
        )

    lines = text.splitlines()

    transaction_blocks = []
    current_block = []

    for line in lines:

        cleaned_line = line.strip()

        if DATE_PATTERN.fullmatch(cleaned_line):

            if current_block:
                transaction_blocks.append(current_block)

            current_block = [cleaned_line]

        elif current_block:
            current_block.append(cleaned_line)

    if current_block:
        transaction_blocks.append(current_block)

    if not transaction_blocks:
        raise PhonePeParsingError(
            "No transaction blocks found."
        )

    transactions = []

    for block_number, block in enumerate(
        transaction_blocks,
        start=1
    ):

        try:
            transaction = parse_transaction_block(block)
            transactions.append(transaction)

        except PhonePeParsingError as error:

            raise PhonePeParsingError(
                f"Transaction block {block_number} failed: {error}"
            ) from error

    return transactions