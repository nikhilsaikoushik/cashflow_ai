import uuid

from datetime import datetime

from sqlalchemy import (
    String,
    Boolean,
    DateTime,
    ForeignKey,
    func
)

from sqlalchemy.dialects.postgresql import UUID

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from backend.app.db.database import Base


class BankAccount(Base):

    __tablename__ = "bank_accounts"

    # Primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Relationship with User
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Bank information
    bank_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    account_last4: Mapped[str | None] = mapped_column(
        String(4),
        nullable=True
    )

    account_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="savings"
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR"
    )

    # Account status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # ORM relationship
    user: Mapped["User"] = relationship(
        back_populates="bank_accounts"
    )

    statements: Mapped[list["StatementUpload"]] = relationship(
    back_populates="bank_account",
)

    transactions: Mapped[list["Transaction"]] = relationship(
    back_populates="bank_account",
)

    statements: Mapped[list["StatementUpload"]] = relationship(
        back_populates="bank_account"
    )

    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="bank_account"
    )