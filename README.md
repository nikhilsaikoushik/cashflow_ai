# Cashflow.ai 
### Personal Financial Intelligence Platform

**Understand your money. Identify spending leaks. Make smarter financial decisions.**

Cashflow.ai is an AI-powered personal financial intelligence platform designed to help individuals understand their spending habits, track their finances and make better financial decisions.

Starting with Indian college students, Cashflow.ai transforms raw financial transactions into meaningful insights through automated expense tracking, financial analytics, personalized recommendations and intelligent financial assistance.

---

## Vision

Most students know how much money they receive, but very few understand where their money actually goes.

Cashflow.ai addresses this problem by helping students:

- Understand their spending patterns.
- Identify unnecessary or recurring expenses.
- Track income and expenses across multiple bank accounts.
- Visualize monthly financial activity.
- Discover potential financial leaks.
- Build better financial habits through personalized insights.

Our philosophy:

> Don't teach people how to spend less money. Help them understand their money well enough to spend it better.

---

##  Product Overview

Cashflow.ai is designed to evolve across three product editions.

### 1. Student Edition — India

Designed for college students with irregular income, primarily from parents or other sources.

Core capabilities:

- Bank statement uploads.
- Multiple bank account support.
- Unified transaction dashboard.
- Automated expense categorization.
- Merchant identification.
- Monthly spending analytics.
- Financial leak detection.
- Personalized financial insights.
- Budget tracking and recommendations.

### 2. Personal Edition — India

Designed for working professionals and individuals with more complex financial requirements.

Capabilities:

- Salary and income tracking.
- Loan and EMI management.
- Credit card tracking.
- Financial goal planning.
- Investment tracking.
- Advanced financial recommendations.

### 3. International Edition

Designed to extend Cashflow.ai into international markets.

Capabilities:

- International banking integrations.
- Multi-currency support.
- Country-specific financial intelligence.
- International financial product integrations.

---

## System Architecture

Cashflow.ai follows a modular monolithic architecture.

```text
                       CASHFLOW.AI
                            |
                 +----------+----------+
                 |                     |
           React Frontend         FastAPI Backend
                 |                     |
             Capacitor           Application Layer
                 |                     |
            Android APK      +----------+----------+
                             |          |          |
                          Database  Statement  Financial
                           Layer   Processing Intelligence
                             |          |          |
                             +----------+----------+
                                        |
                                  PostgreSQL
```

### Core Components

| Component | Responsibility |
|---|---|
| Frontend | User interface and financial dashboards |
| Backend | API endpoints and application logic |
| Database | Persistent storage of users and financial data |
| Statement Processing | Extraction and standardization of bank transactions |
| Financial Intelligence | Expense classification, analytics and personalized insights |
| AI Assistant | Conversational financial assistance |

---

##  Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend and financial intelligence |
| FastAPI | REST API development |
| PostgreSQL | Relational database |
| SQLAlchemy | Object Relational Mapping (ORM) |
| Alembic | Database migrations |
| Pandas | Financial data processing |
| NumPy | Numerical computation |
| PyMuPDF | PDF statement extraction |
| Scikit-learn | Machine learning |
| React.js | Frontend development |
| Capacitor | Android application packaging |
| Recharts | Financial visualizations |
| Docker | Containerization |
| Git & GitHub | Version control |

---

##  Database Architecture

The initial database consists of eight application tables.

| Table | Description |
|---|---|
| `users` | User account information |
| `bank_accounts` | Bank accounts associated with users |
| `statement_uploads` | Uploaded bank statement records |
| `transactions` | Standardized financial transactions |
| `categories` | Expense and income categories |
| `statement_transaction_links` | Relationship between statements and transactions |
| `user_profiles` | Individual financial preferences |
| `transaction_feedback` | User corrections and transaction feedback |

### Multi-Bank Account Architecture

A user can connect multiple bank accounts.

```text
                       USER
                         |
              +----------+----------+
              |          |          |
             SBI       HDFC       ICICI
              |          |          |
              +----------+----------+
                         |
                Unified Transactions
                         |
                Financial Dashboard
```

Each transaction retains its original bank account information while contributing to the user's unified financial view.

The architecture accounts for overlapping statement periods to prevent duplicate transaction records.

---

## 📂 Project Structure

```text
cashflow/
│
├── backend/                              # FastAPI backend
│   │
│   ├── app/
│   │   │
│   │   ├── api/                          # API endpoints
│   │   │   └── v1/
│   │   │       ├── endpoints/
│   │   │       │   ├── auth.py
│   │   │       │   ├── users.py
│   │   │       │   ├── accounts.py
│   │   │       │   ├── statements.py
│   │   │       │   ├── transactions.py
│   │   │       │   └── analytics.py
│   │   │       │
│   │   │       └── router.py
│   │   │
│   │   ├── core/                         # Configuration and security
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── dependencies.py
│   │   │
│   │   ├── db/                           # Database layer
│   │   │   ├── models/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── user.py
│   │   │   │   ├── bank_account.py
│   │   │   │   ├── statement.py
│   │   │   │   ├── category.py
│   │   │   │   ├── transaction.py
│   │   │   │   ├── statement_transaction.py
│   │   │   │   ├── user_profile.py
│   │   │   │   └── transaction_feedback.py
│   │   │   │
│   │   │   ├── database.py
│   │   │   └── session.py
│   │   │
│   │   ├── schemas/                      # Pydantic schemas
│   │   │   ├── user.py
│   │   │   ├── account.py
│   │   │   ├── statement.py
│   │   │   ├── transaction.py
│   │   │   └── analytics.py
│   │   │
│   │   ├── services/                     # Business logic
│   │   │   ├── auth_service.py
│   │   │   ├── account_service.py
│   │   │   ├── statement_service.py
│   │   │   └── transaction_service.py
│   │   │
│   │   ├── repositories/                 # Database query operations
│   │   │   ├── user_repository.py
│   │   │   ├── account_repository.py
│   │   │   └── transaction_repository.py
│   │   │
│   │   └── main.py                       # FastAPI entry point
│   │
│   ├── migrations/                       # Alembic migrations
│   │   ├── versions/
│   │   └── env.py
│   │
│   ├── tests/                            # Backend tests
│   │   ├── test_database.py
│   │   ├── test_users.py
│   │   └── test_transactions.py
│   │
│   └── requirements.txt
│
├── statement_processing/                 # Bank statement engine
│   │
│   ├── parsers/
│   │   ├── base_parser.py
│   │   ├── csv_parser.py
│   │   ├── pdf_parser.py
│   │   └── bank_parsers/
│   │       ├── sbi_parser.py
│   │       ├── hdfc_parser.py
│   │       ├── icici_parser.py
│   │       └── canara_parser.py
│   │
│   ├── detection/
│   │   └── bank_detector.py
│   │
│   ├── normalization/
│   │   └── transaction_normalizer.py
│   │
│   ├── deduplication/
│   │   └── transaction_deduplicator.py
│   │
│   └── validation/
│       └── statement_validator.py
│
├── intelligence/                         # Financial intelligence engine
│   │
│   ├── categorization/
│   │   ├── category_classifier.py
│   │   └── merchant_identifier.py
│   │
│   ├── analytics/
│   │   ├── spending_analysis.py
│   │   ├── income_analysis.py
│   │   └── monthly_summary.py
│   │
│   ├── personalization/
│   │   ├── user_profile_builder.py
│   │   └── feedback_processor.py
│   │
│   ├── leak_detection/
│   │   └── spending_leak_detector.py
│   │
│   └── forecasting/
│       └── expense_forecaster.py
│
├── frontend/                             # React frontend
│   │
│   ├── public/
│   │
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   │   ├── dashboard/
│   │   │   ├── transactions/
│   │   │   ├── charts/
│   │   │   └── common/
│   │   │
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Transactions.jsx
│   │   │   ├── Accounts.jsx
│   │   │   ├── Analytics.jsx
│   │   │   └── Profile.jsx
│   │   │
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── context/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   │
│   ├── capacitor.config.ts
│   └── package.json
│
├── datasets/                             # Development datasets
│   │
│   ├── raw/                              # Synthetic raw statements
│   ├── processed/                        # Processed datasets
│   └── samples/                          # Testing fixtures
│
├── docs/                                 # Documentation
│   ├── architecture.md
│   ├── database_schema.md
│   ├── api_documentation.md
│   └── development_notes.md
│
├── tests/                                # Integration tests
│   ├── test_statement_pipeline.py
│   ├── test_deduplication.py
│   └── test_financial_analytics.py
│
├── .env                                  # Local environment variables
├── .env.example                          # Environment template
├── .gitignore
├── alembic.ini
├── README.md
└── requirements-dev.txt
```

**Note:** This represents the intended project architecture. Some directories and files will be introduced as their respective components are implemented.

### Architecture Responsibilities

| Directory | Responsibility |
|---|---|
| `backend/` | APIs, authentication, database operations and business logic |
| `statement_processing/` | Bank detection, parsing, normalization and deduplication |
| `intelligence/` | Expense classification, analytics and financial insights |
| `frontend/` | React-based user interface |
| `datasets/` | Synthetic financial datasets and testing fixtures |
| `docs/` | Technical and architectural documentation |
| `tests/` | Unit and integration testing |

### Design Principle

The project follows a modular monolithic architecture.

Each major component has a clearly defined responsibility, while modules communicate through well-defined interfaces.

This keeps the initial application simple to develop and deploy while allowing individual components to evolve independently.

---

## ⚙️ Getting Started

### Prerequisites

Install the following:

- Python 3.13+
- PostgreSQL 17 (or Docker)
- Node.js and npm
- Git
- Docker Desktop

### 1. Clone the repository

```bash
git clone https://github.com/nikhilsaikoushik/cashflow_ai.git

cd cashflow_ai
```

### 2. Create a Python virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```powershell
pip install -r backend/requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

```env
DATABASE_URL=postgresql+psycopg://cashflow_user:YOUR_PASSWORD@localhost:5433/cashflow_db
```

Use your own local database credentials.

**Never commit `.env` to GitHub.**

### 5. Start PostgreSQL

If using the existing Docker configuration:

```powershell
docker start cashflow-postgres
```

### 6. Apply database migrations

```powershell
alembic upgrade head
```

### 7. Start the FastAPI server

```powershell
python -m uvicorn backend.app.main:app --reload
```

The backend will be available at:

**API:** `http://127.0.0.1:8000`

**Interactive API documentation:** `http://127.0.0.1:8000/docs`

**Health check:** `http://127.0.0.1:8000/health`

---

##  Financial Intelligence

The financial intelligence engine is designed to introduce:

- Transaction preprocessing and standardization.
- Merchant identification.
- Automated expense categorization.
- Spending pattern analysis.
- Personalized financial baselines.
- Financial leak detection.
- Spending trend analysis and forecasting.
- Personalized financial recommendations.

The system combines shared intelligence with individual user profiles and feedback.

Personalization will initially rely on statistical analysis, adaptive rules and user feedback rather than training a separate machine learning model for every user.

Financial calculations will remain independent of LLM availability. AI assistance will explain verified financial insights rather than independently invent financial figures.

---

## 🔒 Security and Privacy

Financial information is highly sensitive. Security and privacy are important design considerations.

Key safeguards include:

- Secure password hashing.
- Environment-based configuration.
- User-specific data access controls.
- Protection of uploaded bank statements.
- Avoiding storage of complete bank account numbers.
- Transaction-level ownership validation.
- Safe handling of sensitive financial information.
- Appropriate data deletion mechanisms.

Only synthetic or properly redacted financial statements should be used for development and testing.

---

##  Current Development Status

The initial project setup and database architecture have been implemented.

Completed foundation:

- FastAPI application initialized.
- PostgreSQL 17 configured using Docker.
- SQLAlchemy ORM integrated.
- Eight database models created.
- Alembic migration system configured.
- Initial database migration successfully applied.
- Database tables verified in PostgreSQL.

The next development milestone is the **Bank Statement Processing Engine**, beginning with CSV and text-based PDF statements from Indian banks.

---

##  License

This project is currently under development. Licensing details will be added later.

---

**Cashflow.ai — Know your money. Own your financial decisions.**
