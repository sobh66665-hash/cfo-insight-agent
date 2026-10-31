# ADR-001: MVP stack and tenant isolation
- **Status:** Accepted for the initial internal-review MVP; revisit before production.
- **Date:** 2026-10-22

## Context
The repository initially contained only a short README. No framework, database, tests, migrations, or build configuration existed. The first release needs a small client-management interface, CSV validation, deterministic financial calculations, and tests for office-level isolation without taking on a large platform prematurely.

## Decision
- Use Python 3.12+ with FastAPI for request handling and server-rendered Jinja2 templates for a small web UI.
- Use SQLAlchemy 2 for data access. SQLite is the local default; DATABASE_URL can point to another SQLAlchemy-supported database. A production database and migration strategy are not selected yet.
- Use Decimal and explicit rounding for money and percentages; do not use floating-point arithmetic for financial results.
- Keep calculations in pure functions in app/analytics.py, separate from HTTP handlers and any future language-model layer.
- Every client lookup is scoped by office_id; context records use a composite foreign key to ensure the referenced client belongs to the same office. The current user belongs to one office. Multi-office memberships and client-level delegated access are future schema work and must be designed before enabling the hybrid access model in production.
- Store only password hashes; use signed server sessions. Production startup must have SESSION_SECRET configured.
- CSV data is validated and analysed in memory for the current request. Raw imported rows are not persisted in this MVP.
- The current MVP requires human review and does not generate tax advice, export a final report, share reports, or send messages.

## Consequences and limitations
- Dependencies are intentionally limited to web handling, templates, ORM, multipart uploads, and tests.
- SQLite is suitable for local development and tests, not a final multi-tenant production decision. Production needs a managed database, migrations, backups, encryption, retention policy, rate limits, and security review.
- Signed cookies are integrity-protected but not encrypted; only non-sensitive identifiers and CSRF tokens are stored in the session.
- This sign-in implementation is a bootstrap, not enterprise identity management. Before production, add rate limiting, account recovery, MFA/SSO decisions, session revocation, and a reviewed authorization policy.
- This MVP uses row-level office scoping in application queries. Before production, add database-level row-level security where supported, automated tenant-boundary tests for every resource, and a threat-model review.
- CSV preview is a client-side convenience; the server is the source of truth for parsing and validation.
