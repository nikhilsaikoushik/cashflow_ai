# Cashflow.ai — System Architecture

## 1. Architecture Style
Modular Monolith

## 2. Frontend
- React.js
- Recharts
- Capacitor for Android packaging

## 3. Backend
- Python
- FastAPI
- SQLAlchemy
- Pydantic

## 4. Database
- PostgreSQL

## 5. Data Processing
- Pandas
- NumPy
- PyMuPDF

## 6. Financial Intelligence
- Transaction categorization
- Merchant recognition
- Spending analysis
- Recurring expense detection
- Financial leak detection
- Personalized recommendations

## 7. Data Collection
- Monthly bank statement uploads
- PDF and CSV support
- Multiple bank accounts per user
- Transaction deduplication

## 8. AI Integration
- Optional LLM assistant
- Backend-verified financial calculations
- No LLM dependency for core analytics

## 9. Multi-Bank Account Architecture

- Each user can register multiple bank accounts.
- Each bank account is maintained independently.
- Users can upload statements for different banks.
- All transactions are aggregated into one unified financial view.
- Users can filter analytics by individual bank account.
- Transactions retain their source account reference.
- Duplicate transactions must be detected during statement imports.
- Internal transfers between a user's accounts must not inflate
  combined income or expenditure.