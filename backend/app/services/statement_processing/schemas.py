from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# Supported transaction directions
TransactionDirection = Literal["DEBIT", "CREDIT"]


# Financial transaction classifications
TransactionType = Literal[
    "INCOME",
    "EXPENSE",
    "INTERNAL_TRANSFER",
    "LOAN_DISBURSEMENT",
    "LOAN_REPAYMENT",
    "INTEREST",
    "FEE",
    "REFUND",
    "UNKNOWN",
]


# Supported statement providers
StatementProvider = Literal[
    "SBI",
    "HDFC",
    "CANARA",
    "ICICI",
    "PHONEPE",
]


class StandardTransaction(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    # Transaction information
    transaction_date: datetime

    description: str = Field(
        min_length=1,
        max_length=1000
    )

    # Financial information
    amount: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=2
    )

    direction: TransactionDirection

    transaction_type: TransactionType = "UNKNOWN"

    currency: str = Field(
        default="INR",
        min_length=3,
        max_length=3
    )

    # Optional running balance
    balance: Decimal | None = None

    # Source information
    provider: StatementProvider

    account_id: UUID | None = None

    account_last4: str | None = Field(
        default=None,
        pattern=r"^\d{4}$"
    )

    # Original transaction references
    bank_transaction_id: str | None = None

    utr_number: str | None = None