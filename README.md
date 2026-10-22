# CFO Insight Agent

AI-assisted financial analysis, cash-flow forecasting, and CFO insights for accounting firms and SMEs across Egypt and the Gulf.

> **Current stage:** internal-review MVP foundation. This is not production-ready and must not be used with real client data.

## Included in this MVP

- Office-scoped client list and client profile/summary.
- Optional activity, country, currency, fiscal-year start month, owner goal, events, and assumptions.
- CSV upload with column mapping and a first-rows preview, plus server-side validation.
- Two deterministic analyses: monthly gross margin/revenue changes, and preliminary expense-increase/overdue-receivables signals.
- Decimal-based calculations, calculation notes, source-row counts, validation errors, and warnings.
- Signed login sessions, password hashing, CSRF tokens on forms, and office-scoped client queries.
- Synthetic-only test fixtures and a GitHub Actions CI workflow.

Not yet operational in the web routes: persistence of imported transaction rows, workspace switching, delegated-access enforcement across every endpoint, report approval UI/workflow, scheduled retention/deletion, and backup expiry automation. The new governance tables and service-level tests are groundwork only. Also not included: tax calculations/advice, automatic FX conversion, external accounting integrations, final report export, automated sharing, or production deployment.

## Requirements

- Python 3.12 or newer
- pip

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies:

   python -m pip install -r requirements.txt

3. Set environment variables. Copy .env.example to .env for reference, but export the variables in your shell or use a local environment loader. Do not commit .env.

   - APP_ENV=development for local use.
   - DATABASE_URL=sqlite:///./cfo_insight.db for the local database.
   - SESSION_SECRET should be a unique, random value even in development. Production startup refuses to run without it.
   - MAX_UPLOAD_BYTES and MAX_CSV_ROWS can override upload limits.
   - DEMO_PASSWORD is used only by the synthetic seed script; it must be at least 12 characters.

4. Create the local schema and an optional synthetic demo account:

   python -m app.init_db
   # Optional: set DEMO_PASSWORD to a unique value, then run:
   python -m app.seed_demo

   Demo login email: demo@example.test; its password is the value you set in DEMO_PASSWORD. No default password is provided. The demo data is synthetic.

5. Start the app:

   uvicorn app.main:app --reload

   Open http://127.0.0.1:8000. /health reports application liveness only; it is not a database readiness or security check.

## CSV contract

Required mapped columns: date, revenue, and cost of sales. Dates must be YYYY-MM-DD; amounts must be valid decimal strings. Currency must be explicitly mapped or set on the client profile. If multiple currencies occur, combined analysis is blocked. No exchange rates or tax treatment are assumed.

Optional mapped columns: operating expenses, invoice due date, invoice paid date, and receivable amount. An unmapped operating-expense column is explicitly warned about; its displayed zero values do not mean that expenses were actually zero. If a mapped optional value is blank, it is not silently filled with a substitute.

The CSV is analysed in memory and is not persisted as imported transaction rows. Keep file sizes within configured limits and use synthetic data only until the security review is complete.

## Run tests and static compilation

   python -m compileall -q app tests
   python -m pytest -q

GitHub Actions runs these checks on pushes to main and mvp/foundation, and on pull requests to main.

## Governance schema groundwork (not production-enabled)

This branch adds a multi-workspace schema, company-to-accounting-firm grant records, persistent financial-record models, analysis/review records, configurable retention policies, deletion events, and audit events. It also adds service-level authorization and retention deadline helpers with synthetic-data tests. The existing login, client pages, and CSV upload routes still use the legacy office-scoped model; the upload route continues to analyze CSV rows in memory until a separately reviewed integration change is completed. The first Alembic revision is an additive bootstrap for internal review, not a production migration strategy. Do not treat these tables alone as an operational security boundary.

## Security and review boundaries

- Every client route scopes client queries to the authenticated user's office_id; a missing or foreign-office client returns 404.
- The current schema supports one office per user. The planned independent-company and delegated-accounting-office model is not fully implemented.
- Use a strong unique SESSION_SECRET; do not commit credentials, .env, customer data, or production exports.
- Before production: choose and harden database/hosting architecture, add schema migrations, review authentication/session controls, add rate limiting and audit logging, verify CSRF/security headers and upload controls, perform penetration testing, define backup/retention and incident response, and test all tenant boundaries.
- All analytical results are **internal drafts for human review**. The review checklist is session-only; no durable approval, tax calculations, client messaging, report distribution, or production deployment is implemented.

## Architecture decisions

See docs/decisions/ADR-001-mvp-stack-and-tenant-isolation.md and docs/financial-methodology.md.
