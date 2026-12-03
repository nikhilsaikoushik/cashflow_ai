# Cashflow.ai Database Schema

## Database
PostgreSQL

## Core Tables

1. users
2. bank_accounts
3. statement_uploads
4. transactions
5. categories
6. statement_transaction_links
7. user_profiles
8. transaction_feedback

## Relationships

- One user can have multiple bank accounts.
- One bank account can have multiple statement uploads.
- One bank account can have multiple transactions.
- One category can classify multiple transactions.
- One transaction can appear in multiple statement uploads.
- One user has one primary financial profile.
- One transaction can have multiple feedback records.

## Financial Data Rules

- Store monetary values using NUMERIC(14,2).
- Use UUID primary keys.
- Store timestamps consistently in UTC.
- Preserve original bank transaction descriptions.
- Maintain transaction source account references.
- Detect duplicate transactions during imports.
- Support overlapping statement periods.
- Track internal transfers separately from income and expenses.
- Never store complete bank account numbers unnecessarily.
