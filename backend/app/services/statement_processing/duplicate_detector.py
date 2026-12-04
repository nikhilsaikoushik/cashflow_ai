from dataclasses import dataclass
from enum import Enum
from uuid import UUID
from decimal import Decimal

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)


class MatchStatus(str, Enum):
    EXACT_MATCH = "EXACT_MATCH"
    STRONG_MATCH = "STRONG_MATCH"
    POSSIBLE_MATCH = "POSSIBLE_MATCH"
    AMBIGUOUS_MATCH = "AMBIGUOUS_MATCH"
    INTEGRITY_CONFLICT = "INTEGRITY_CONFLICT"
    NO_MATCH = "NO_MATCH"


class MatchMethod(str, Enum):
    PROVIDER_TRANSACTION_ID = "PROVIDER_TRANSACTION_ID"
    UTR = "UTR"
    FINGERPRINT = "FINGERPRINT"
    MULTIPLE = "MULTIPLE"
    NONE = "NONE"


@dataclass
class DuplicateMatchResult:
    status: MatchStatus
    method: MatchMethod
    existing_transaction_id: UUID | None
    explanation: str


def normalize_identifier(value: str | None) -> str | None:

    if value is None:
        return None

    normalized = value.strip().upper()

    return normalized or None


def detect_duplicate(
    incoming: StandardTransaction,
    existing_transactions: list[dict],
    incoming_fingerprint: str | None = None,
) -> DuplicateMatchResult:

    exact_candidates = []
    utr_candidates = []
    fingerprint_candidates = []
    integrity_conflicts = []

    incoming_transaction_id = normalize_identifier(
        incoming.bank_transaction_id
    )

    incoming_utr = normalize_identifier(
        incoming.utr_number
    )

    # Priority 1: Provider transaction ID
    if incoming_transaction_id:

        for existing in existing_transactions:

            existing_transaction_id = normalize_identifier(
                existing.get("bank_transaction_id")
            )

            if (
                existing.get("provider") == incoming.provider
                and existing_transaction_id == incoming_transaction_id
            ):

                amount_matches = (
                    Decimal(str(existing["amount"])) == incoming.amount
                )

                direction_matches = (
                    existing["direction"] == incoming.direction
                )

                if amount_matches and direction_matches:
                    exact_candidates.append(existing)

                else:
                    integrity_conflicts.append(
                        (
                            existing,
                            MatchMethod.PROVIDER_TRANSACTION_ID,
                        )
                    )

    # Priority 2: UTR
    if incoming_utr:

        for existing in existing_transactions:

            existing_utr = normalize_identifier(
                existing.get("utr_number")
            )

            if existing_utr != incoming_utr:
                continue

            amount_matches = (
                Decimal(str(existing["amount"])) == incoming.amount
            )

            direction_matches = (
                existing["direction"] == incoming.direction
            )

            if amount_matches and direction_matches:
                utr_candidates.append(existing)

            else:
                integrity_conflicts.append(
                    (
                        existing,
                        MatchMethod.UTR,
                    )
                )

    # Integrity conflicts take priority.
    if integrity_conflicts:

        conflict_methods = {
            method
            for _, method in integrity_conflicts
        }

        if len(conflict_methods) > 1:
            conflict_method = MatchMethod.MULTIPLE
        else:
            conflict_method = next(iter(conflict_methods))

        return DuplicateMatchResult(
            status=MatchStatus.INTEGRITY_CONFLICT,
            method=conflict_method,
            existing_transaction_id=None,
            explanation=(
                "An existing transaction shares an identifier with "
                "the incoming transaction, but its amount or direction "
                "does not match. Manual investigation is required."
            ),
        )

    # Collect valid strong candidate IDs.
    strong_candidate_ids = {
        candidate["id"]
        for candidate in exact_candidates + utr_candidates
    }

    # Multiple distinct strong candidates.
    if len(strong_candidate_ids) > 1:

        return DuplicateMatchResult(
            status=MatchStatus.AMBIGUOUS_MATCH,
            method=MatchMethod.MULTIPLE,
            existing_transaction_id=None,
            explanation=(
                "Multiple existing transactions match through "
                "different strong identifiers."
            ),
        )

    # One strong candidate.
    if len(strong_candidate_ids) == 1:

        candidate_id = next(iter(strong_candidate_ids))

        if any(
            candidate["id"] == candidate_id
            for candidate in exact_candidates
        ):

            return DuplicateMatchResult(
                status=MatchStatus.EXACT_MATCH,
                method=MatchMethod.PROVIDER_TRANSACTION_ID,
                existing_transaction_id=candidate_id,
                explanation=(
                    "Same provider transaction ID, amount and direction."
                ),
            )

        return DuplicateMatchResult(
            status=MatchStatus.STRONG_MATCH,
            method=MatchMethod.UTR,
            existing_transaction_id=candidate_id,
            explanation="Same UTR, amount and direction.",
        )

    # Fingerprint candidates.
    if incoming_fingerprint:

        for existing in existing_transactions:

            if existing.get("fingerprint") == incoming_fingerprint:
                fingerprint_candidates.append(existing)

    unique_fingerprint_ids = {
        candidate["id"]
        for candidate in fingerprint_candidates
    }

    if len(unique_fingerprint_ids) > 1:

        return DuplicateMatchResult(
            status=MatchStatus.AMBIGUOUS_MATCH,
            method=MatchMethod.FINGERPRINT,
            existing_transaction_id=None,
            explanation=(
                "Multiple transactions share the same fingerprint."
            ),
        )

    if len(unique_fingerprint_ids) == 1:

        candidate_id = next(iter(unique_fingerprint_ids))

        return DuplicateMatchResult(
            status=MatchStatus.POSSIBLE_MATCH,
            method=MatchMethod.FINGERPRINT,
            existing_transaction_id=candidate_id,
            explanation=(
                "Matching fingerprint; additional validation is required."
            ),
        )

    # No match.
    return DuplicateMatchResult(
        status=MatchStatus.NO_MATCH,
        method=MatchMethod.NONE,
        existing_transaction_id=None,
        explanation="No matching transaction found.",
    )