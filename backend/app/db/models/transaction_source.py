import uuid

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Text,
    DateTime,
    Numeric,
    Integer,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func,
    text,
)

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base


class TransactionSource(Base):

    __tablename__ = "transaction_sources"

    __table_args__ = (
        UniqueConstraint(
            "statement_id",
            "source_row_number",
            name="uq_source_statement_row"
        ),
        CheckConstraint(
            "source_amount > 0",
            name="check_source_amount_positive"
        ),
        CheckConstraint(
            "source_direction IN ('DEBIT', 'CREDIT')",
            name="check_source_direction"
        ),
        CheckConstraint(
            "source_row_number IS NULL OR source_row_number > 0",
            name="check_source_row_number_positive"
        ),
        CheckConstraint(
            "resolution_status IN ('LINKED', 'PENDING_REVIEW', 'REJECTED')",
            name="check_source_resolution_status"
        ),
        CheckConstraint(
            """
            (resolution_status = 'LINKED' AND transaction_id IS NOT NULL)
            OR
            (
                resolution_status IN ('PENDING_REVIEW', 'REJECTED')
                AND transaction_id IS NULL
            )
            """,
            name="check_source_resolution_consistency"
        ),
    )

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Canonical transaction (nullable until resolved)
    transaction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    # Original statement
    statement_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("statement_uploads.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Optional source bank account
    source_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("bank_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Original record position
    source_row_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    # Provider-specific identifiers
    provider_transaction_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True
    )

    utr_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True
    )

    # Original transaction information
    raw_description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    source_transaction_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    source_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False
    )

    source_direction: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    source_currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR"
    )

    # Duplicate-resolution information
    fingerprint: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        index=True
    )

    resolution_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="LINKED",
        server_default=text("'LINKED'")
    )

    match_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    match_explanation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    transaction: Mapped["Transaction | None"] = relationship(
        back_populates="sources"
    )

    statement: Mapped["StatementUpload"] = relationship(
        back_populates="sources"
    )

    source_account: Mapped["BankAccount | None"] = relationship()