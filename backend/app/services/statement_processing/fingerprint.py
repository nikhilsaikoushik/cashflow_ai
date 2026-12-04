import hashlib
import re
import unicodedata

from decimal import Decimal
from uuid import UUID

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)


def normalize_description(description: str) -> str:
    """
    Normalize transaction descriptions for fingerprint generation.
    """

    description = unicodedata.normalize("NFKC", description)

    description = description.casefold()

    description = re.sub(r"\s+", " ", description)

    description = description.strip()

    return description


def generate_transaction_fingerprint(
    transaction: StandardTransaction,
    account_id: UUID,
) -> str:
    """
    Generate a deterministic SHA-256 fingerprint.
    """

    normalized_description = normalize_description(
        transaction.description
    )

    normalized_amount = format(
        Decimal(transaction.amount).quantize(Decimal("0.01")),
        ".2f"
    )

    fingerprint_data = "|".join([
        transaction.transaction_date.isoformat(),
        normalized_amount,
        transaction.direction,
        normalized_description,
        str(account_id),
    ])

    return hashlib.sha256(
        fingerprint_data.encode("utf-8")
    ).hexdigest()