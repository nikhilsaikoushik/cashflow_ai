
import re

from datetime import datetime
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)


class CanaraParsingError(Exception):
    pass


DATE_PATTERN = re.compile(r"^\d{2}-\d{2}-\d{4}$")

AMOUNT_PATTERN = re.compile(
    r"^(?:₹|INR)?\s*(-?[\d,]+\.\d{2})$"
)

REFERENCE_PATTERN = re.compile(
    r"^Chq:\s*(\S*)$",
    re.IGNORECASE,
)


def parse_amount(value: str) -> Decimal:
    cleaned = value.replace(",", "").strip()

    try:
        amount = Decimal(cleaned)
    except InvalidOperation as error:
        raise CanaraParsingError(
            f"Invalid Canara amount: {value}"
        ) from error

    return amount


def extract_opening_balance(page_texts: list[str]) -> Decimal:
    first_page = page_texts[0]

    lines = [
        line.strip()
        for line in first_page.splitlines()
        if line.strip()
    ]

    for index, line in enumerate(lines):

        if line.casefold() == "opening balance":

            if index + 1 >= len(lines):
                break

            match = AMOUNT_PATTERN.fullmatch(
                lines[index + 1]
            )

            if match:
                return parse_amount(match.group(1))

    raise CanaraParsingError(
        "Opening balance was not found on the first page."
    )


def extract_transaction_blocks(
    page_texts: list[str],
) -> list[list[str]]:

    blocks = []
    current_block = []

    for page_text in page_texts:

        for raw_line in page_text.splitlines():

            line = raw_line.strip()

            if not line:
                continue

            # Ignore repeated table headers and page footers.
            if line.casefold() in {
                "date",
                "particulars",
                "deposits",
                "withdrawals",
                "balance",
            }:
                continue

            if re.fullmatch(
                r"page\s+\d+",
                line,
                re.IGNORECASE,
            ):
                continue

            if DATE_PATTERN.fullmatch(line):

                if current_block:
                    blocks.append(current_block)

                current_block = [line]

            elif current_block:
                current_block.append(line)

    if current_block:
        blocks.append(current_block)

    return blocks


def parse_transaction_block(
    block: list[str],
    previous_balance: Decimal,
) -> tuple[StandardTransaction, Decimal]:

    if not block or not DATE_PATTERN.fullmatch(block[0]):
        raise CanaraParsingError(
            "Transaction block has an invalid date."
        )

    transaction_date = datetime.strptime(
        block[0],
        "%d-%m-%Y",
    )

    reference = None
    amount_values = []
    narration_lines = []

    for line in block[1:]:

        reference_match = REFERENCE_PATTERN.fullmatch(line)

        if reference_match:
            reference = reference_match.group(1) or None
            continue

        amount_match = AMOUNT_PATTERN.fullmatch(line)

        if amount_match:
            amount_values.append(
                parse_amount(amount_match.group(1))
            )
            continue

        narration_lines.append(line)

    if len(amount_values) != 2:
        raise CanaraParsingError(
            "Expected transaction amount and running balance."
        )

    transaction_amount = amount_values[0]
    current_balance = amount_values[1]

    if transaction_amount <= 0:
        raise CanaraParsingError(
            "Transaction amount must be greater than zero."
        )

    description = " ".join(narration_lines).strip()

    if not description:
        raise CanaraParsingError(
            "Transaction description is missing."
        )

    upper_description = description.upper()

    # Explicit UPI direction takes precedence.
    if "UPI/DR/" in upper_description:
        direction = "DEBIT"

    elif "UPI/CR/" in upper_description:
        direction = "CREDIT"

    else:
        # Infer direction from the verified running balance.
        balance_change = current_balance - previous_balance

        if balance_change > 0:
            direction = "CREDIT"

        elif balance_change < 0:
            direction = "DEBIT"

        else:
            raise CanaraParsingError(
                "Cannot infer transaction direction from balance."
            )

    expected_balance = (
        previous_balance + transaction_amount
        if direction == "CREDIT"
        else previous_balance - transaction_amount
    )

    if expected_balance != current_balance:
        raise CanaraParsingError(
            "Running balance does not reconcile with transaction amount."
        )

    transaction_type = (
        "INTEREST"
        if "INT" in upper_description
        else "UNKNOWN"
    )

    try:
        transaction = StandardTransaction(
            transaction_date=transaction_date,
            description=description,
            amount=transaction_amount,
            direction=direction,
            transaction_type=transaction_type,
            balance=current_balance,
            provider="CANARA",
            bank_transaction_id=reference,
            currency="INR",
        )

    except (ValueError, ValidationError) as error:
        raise CanaraParsingError(
            "Unable to standardize Canara transaction."
        ) from error

    return transaction, current_balance


def parse_canara_statement(
    page_texts: list[str],
) -> list[StandardTransaction]:

    if not page_texts or not any(
        page.strip() for page in page_texts
    ):
        raise CanaraParsingError(
            "Canara statement is empty."
        )

    combined_text = "\n".join(page_texts).casefold()

    if not any(
        marker in combined_text
        for marker in (
            "canara aspire",
            "cnrb",
            "canara bank",
        )
    ):
        raise CanaraParsingError(
            "Statement does not contain Canara Bank markers."
        )

    previous_balance = extract_opening_balance(page_texts)

    blocks = extract_transaction_blocks(page_texts)

    if not blocks:
        raise CanaraParsingError(
            "No Canara transactions were found."
        )

    transactions = []

    seen_references = {}

    for block_number, block in enumerate(blocks, start=1):

        try:
            transaction, current_balance = parse_transaction_block(
                block,
                previous_balance,
            )

            reference = transaction.bank_transaction_id

            if reference and reference in seen_references:

                previous = seen_references[reference]

                if previous != transaction:
                    raise CanaraParsingError(
                        "Duplicate reference has conflicting transaction data."
                    )

                # Ignore identical records repeated across pages.
                continue

            if reference:
                seen_references[reference] = transaction

            transactions.append(transaction)
            previous_balance = current_balance

        except CanaraParsingError as error:
            raise CanaraParsingError(
                f"Canara transaction block {block_number} failed: {error}"
            ) from error

    return transactions
