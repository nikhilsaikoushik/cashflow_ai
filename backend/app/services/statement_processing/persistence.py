from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo
from decimal import Decimal
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.db.models import (
    BankAccount,
    StatementUpload,
    Transaction,
    TransactionSource,
)

from backend.app.services.statement_processing.schemas import (
    StandardTransaction,
)

from backend.app.services.statement_processing.fingerprint import (
    generate_transaction_fingerprint,
)

from backend.app.services.statement_processing.duplicate_detector import (
    detect_duplicate,
    normalize_identifier,
    DuplicateMatchResult,
    MatchStatus,
)


IST = ZoneInfo("Asia/Kolkata")


class PersistenceError(Exception):
    pass


class StatementNotFoundError(PersistenceError):
    pass


class BankAccountOwnershipError(PersistenceError):
    pass


class ProviderMismatchError(PersistenceError):
    pass


class AccountMismatchError(PersistenceError):
    pass


@dataclass
class TransactionPersistenceResult:
    status: MatchStatus
    transaction_id: UUID | None
    explanation: str


@dataclass
class PersistenceSummary:
    created: int = 0
    matched: int = 0
    review_required: int = 0
    sources_created: int = 0
    results: list[TransactionPersistenceResult] = field(
        default_factory=list
    )


def normalize_transaction_datetime(
    value: datetime,
) -> datetime:

    if value.tzinfo is None:
        return value.replace(tzinfo=IST)

    return value.astimezone(IST)


def validate_statement_ownership(
    session: Session,
    user_id: UUID,
    statement_id: UUID,
) -> StatementUpload:

    statement = session.scalar(
        select(StatementUpload).where(
            StatementUpload.id == statement_id,
            StatementUpload.user_id == user_id,
        )
    )

    if statement is None:
        raise StatementNotFoundError(
            "Statement not found or does not belong to this user."
        )

    if statement.account_id is not None:

        account_exists = session.scalar(
            select(BankAccount.id).where(
                BankAccount.id == statement.account_id,
                BankAccount.user_id == user_id,
            )
        )

        if account_exists is None:
            raise BankAccountOwnershipError(
                "Statement references an account "
                "that does not belong to this user."
            )

    return statement


def load_existing_transaction_sources(
    session: Session,
    user_id: UUID,
    incoming: StandardTransaction,
    incoming_fingerprint: str | None = None,
) -> list[dict]:

    conditions = []

    provider_transaction_id = normalize_identifier(
        incoming.bank_transaction_id
    )

    if provider_transaction_id:

        conditions.append(
            (
                StatementUpload.provider == incoming.provider
            )
            &
            (
                func.upper(
                    func.trim(
                        TransactionSource.provider_transaction_id
                    )
                ) == provider_transaction_id
            )
        )

    utr_number = normalize_identifier(
        incoming.utr_number
    )

    if utr_number:

        conditions.append(
            func.upper(
                func.trim(
                    TransactionSource.utr_number
                )
            ) == utr_number
        )

    if incoming_fingerprint:

        conditions.append(
            TransactionSource.fingerprint == incoming_fingerprint
        )

    if not conditions:
        return []

    query = (
        select(
            Transaction.id.label("id"),
            StatementUpload.provider.label("provider"),
            TransactionSource.provider_transaction_id.label(
                "bank_transaction_id"
            ),
            TransactionSource.utr_number.label("utr_number"),
            TransactionSource.source_amount.label("amount"),
            TransactionSource.source_direction.label("direction"),
            TransactionSource.fingerprint.label("fingerprint"),
        )
        .join(
            TransactionSource,
            TransactionSource.transaction_id == Transaction.id,
        )
        .join(
            StatementUpload,
            StatementUpload.id == TransactionSource.statement_id,
        )
        .where(
            Transaction.user_id == user_id,
            or_(*conditions),
        )
    )

    results = session.execute(query).mappings().all()

    return [dict(result) for result in results]

def load_existing_pending_sources(
    session: Session,
    user_id: UUID,
    incoming: StandardTransaction,
    incoming_fingerprint: str | None = None,
) -> list[dict]:

    conditions = []

    provider_transaction_id = normalize_identifier(
        incoming.bank_transaction_id
    )

    if provider_transaction_id:
        conditions.append(
            (
                StatementUpload.provider == incoming.provider
            )
            &
            (
                func.upper(
                    func.trim(
                        TransactionSource.provider_transaction_id
                    )
                ) == provider_transaction_id
            )
        )

    utr_number = normalize_identifier(incoming.utr_number)

    if utr_number:
        conditions.append(
            func.upper(
                func.trim(TransactionSource.utr_number)
            ) == utr_number
        )

    if incoming_fingerprint:
        conditions.append(
            TransactionSource.fingerprint == incoming_fingerprint
        )

    if not conditions:
        return []

    query = (
        select(
            StatementUpload.provider.label("provider"),
            TransactionSource.provider_transaction_id.label(
                "bank_transaction_id"
            ),
            TransactionSource.utr_number.label("utr_number"),
            TransactionSource.source_amount.label("amount"),
            TransactionSource.source_direction.label("direction"),
            TransactionSource.fingerprint.label("fingerprint"),
            TransactionSource.match_status.label("match_status"),
            TransactionSource.match_explanation.label(
                "match_explanation"
            ),
        )
        .join(
            StatementUpload,
            StatementUpload.id == TransactionSource.statement_id,
        )
        .where(
            StatementUpload.user_id == user_id,
            TransactionSource.resolution_status == "PENDING_REVIEW",
            or_(*conditions),
        )
    )

    results = session.execute(query).mappings().all()

    return [dict(result) for result in results]

def find_existing_pending_source(
    incoming: StandardTransaction,
    pending_sources: list[dict],
    incoming_fingerprint: str | None = None,
) -> dict | None:

    incoming_id = normalize_identifier(
        incoming.bank_transaction_id
    )

    incoming_utr = normalize_identifier(
        incoming.utr_number
    )

    for existing in pending_sources:

        same_provider_id = (
            incoming_id is not None
            and existing["provider"] == incoming.provider
            and normalize_identifier(
                existing["bank_transaction_id"]
            ) == incoming_id
        )

        same_utr = (
            incoming_utr is not None
            and normalize_identifier(
                existing["utr_number"]
            ) == incoming_utr
        )

        same_fingerprint = (
            incoming_fingerprint is not None
            and existing["fingerprint"] == incoming_fingerprint
        )

        same_amount = (
            Decimal(str(existing["amount"])) == incoming.amount
        )

        same_direction = (
            existing["direction"] == incoming.direction
        )

        if (
            (same_provider_id or same_utr or same_fingerprint)
            and same_amount
            and same_direction
        ):
            return existing

    return None

def persist_statement_transactions(
    session: Session,
    user_id: UUID,
    statement_id: UUID,
    transactions: list[StandardTransaction],
) -> PersistenceSummary:

    statement = validate_statement_ownership(
        session,
        user_id,
        statement_id,
    )

    summary = PersistenceSummary()

    for row_number, incoming in enumerate(
        transactions,
        start=1,
    ):

        # Ensure transaction provider matches its statement.
        if incoming.provider != statement.provider:
            raise ProviderMismatchError(
                "Transaction provider does not match statement provider."
            )

        # The statement's account association is authoritative.
        if (
            incoming.account_id is not None
            and incoming.account_id != statement.account_id
        ):
            raise AccountMismatchError(
                "Transaction account does not match statement account."
            )

        account_id = statement.account_id

        # Generate account-specific fingerprint when possible.
        fingerprint = None

        if account_id is not None:
            fingerprint = generate_transaction_fingerprint(
                incoming,
                account_id,
            )
        # Check whether this exact unresolved source was already recorded.
        pending_sources = load_existing_pending_sources(
            session=session,
            user_id=user_id,
            incoming=incoming,
            incoming_fingerprint=fingerprint,
        )

        existing_pending = find_existing_pending_source(
            incoming=incoming,
            pending_sources=pending_sources,
            incoming_fingerprint=fingerprint,
        )

        if existing_pending is not None:

            existing_status = (
                MatchStatus(existing_pending["match_status"])
                if existing_pending["match_status"]
                else MatchStatus.POSSIBLE_MATCH
            )

            explanation = (
                "This transaction source was already recorded "
                "as pending review. No duplicate source was created."
            )

            summary.review_required += 1

            summary.results.append(
                TransactionPersistenceResult(
                    status=existing_status,
                    transaction_id=None,
                    explanation=explanation,
                )
            )

            continue
        # Retrieve possible existing matches.
        existing_transactions = load_existing_transaction_sources(
            session=session,
            user_id=user_id,
            incoming=incoming,
            incoming_fingerprint=fingerprint,
        )

        # Apply existing duplicate detection logic.
        match: DuplicateMatchResult = detect_duplicate(
            incoming=incoming,
            existing_transactions=existing_transactions,
            incoming_fingerprint=fingerprint,
        )

        # Only strong matches can be linked automatically.
        if match.status in (
            MatchStatus.EXACT_MATCH,
            MatchStatus.STRONG_MATCH,
        ):

            canonical_transaction = session.get(
                Transaction,
                match.existing_transaction_id,
            )

            if (
                canonical_transaction is None
                or canonical_transaction.user_id != user_id
            ):
                raise PersistenceError(
                    "Matched transaction could not be verified."
                )

            # Enrich an unknown account association when reliable
            # bank-statement information becomes available.
            if (
                canonical_transaction.account_id is None
                and account_id is not None
            ):
                canonical_transaction.account_id = account_id

            summary.matched += 1

        elif match.status == MatchStatus.NO_MATCH:

            canonical_transaction = Transaction(
                user_id=user_id,
                account_id=account_id,
                transaction_date=normalize_transaction_datetime(
                    incoming.transaction_date
                ),
                description=incoming.description,
                amount=incoming.amount,
                direction=incoming.direction,
                transaction_type=incoming.transaction_type,
            )

            session.add(canonical_transaction)
            session.flush()

            summary.created += 1

        else:
            # Possible, ambiguous and conflicting matches must
            # never be automatically merged or double-counted.

            source = TransactionSource(
                transaction_id=None,
                statement_id=statement.id,
                source_account_id=account_id,
                source_row_number=row_number,
                provider_transaction_id=incoming.bank_transaction_id,
                utr_number=incoming.utr_number,
                raw_description=incoming.description,
                source_transaction_date=normalize_transaction_datetime(
                    incoming.transaction_date
                ),
                source_amount=incoming.amount,
                source_direction=incoming.direction,
                source_currency=incoming.currency,
                fingerprint=fingerprint,
                resolution_status="PENDING_REVIEW",
                match_status=match.status.value,
                match_explanation=match.explanation,
            )

            session.add(source)
            session.flush()

            summary.review_required += 1
            summary.sources_created += 1

            summary.results.append(
                TransactionPersistenceResult(
                    status=match.status,
                    transaction_id=None,
                    explanation=match.explanation,
                )
            )

            continue
        # Preserve the original source record.
        source = TransactionSource(
            transaction_id=canonical_transaction.id,
            statement_id=statement.id,
            source_account_id=account_id,
            source_row_number=row_number,
            provider_transaction_id=incoming.bank_transaction_id,
            utr_number=incoming.utr_number,
            raw_description=incoming.description,
            source_transaction_date=normalize_transaction_datetime(
                incoming.transaction_date
            ),
            source_amount=incoming.amount,
            source_direction=incoming.direction,
            source_currency=incoming.currency,
            fingerprint=fingerprint,
            resolution_status="LINKED",
            match_status=match.status.value,
            match_explanation=match.explanation,
        )

        session.add(source)
        session.flush()

        summary.sources_created += 1

        summary.results.append(
            TransactionPersistenceResult(
                status=match.status,
                transaction_id=canonical_transaction.id,
                explanation=match.explanation,
            )
        )

    return summary