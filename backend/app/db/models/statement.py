import uuid

from datetime import datetime, date

from sqlalchemy import (
    String,
    Date,
    DateTime,
    Integer,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    func
)

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.database import Base
from backend.app.db.models.transaction_source import TransactionSource


class StatementUpload(Base):

    __tablename__ = "statement_uploads"

    __table_args__ = (
    UniqueConstraint(
        "user_id",
        "file_hash",
        name="uq_statement_user_file_hash"
    ),
    CheckConstraint(
        "period_end >= period_start",
        name="check_statement_period"
    ),
)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Statement owner
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Associated bank account (optional for payment providers)
    account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("bank_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Statement provider
    provider: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    file_format: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    period_start: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    period_end: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    processing_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    total_transactions: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    bank_account: Mapped["BankAccount | None"] = relationship(
        back_populates="statements"
    )

    sources: Mapped[list["TransactionSource"]] = relationship(
    back_populates="statement",
    cascade="all, delete-orphan"
    )