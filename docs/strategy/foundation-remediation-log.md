# CFO Insight — Foundation Remediation Log

**Branch:** `mvp/foundation`  
**Scope:** First safe remediation after repository review  
**Environment:** Development branch only; no production deployment.

## Changes made

1. Removed the implicit SAR fallback when creating a journal entry. Journal creation now requires an explicitly configured client currency.
2. Added a reusable `require_currency` domain helper. It trims and uppercases a supplied three-letter ASCII alphabetic code and rejects missing or malformed values.
3. Added focused tests for valid normalization and missing/malformed currency values.
4. Preserved the existing journal validation and maker-checker behavior; no broader role or approval model was introduced.

## Why

A journal must not silently inherit a currency that the client did not configure. This could misstate the unit of account and mislead subsequent reporting. The new behavior fails closed and asks the operator to configure the client currency first.

## Not changed

- No database schema or migration changes.
- No production deployment or merge.
- No autonomous posting or external integrations.
- No real customer data.
- No claim that the whole ledger or application is production-ready.

## Known limitations remaining

- Fiscal period validation in the HTTP workflow currently constructs an open calendar-year period; formal period setup/closing is not implemented.
- Maker-checker is a minimum guard only; role-based authorization and durable approver/poster identity/audit history remain incomplete.
- Imported CSV transactions are analyzed in memory rather than persisted as source records.
- Evidence, audit findings, enterprise risks, process maps, decision assessments, and action tracking are not yet implemented.
- Tenant isolation and production security require a dedicated review and tests.

## Verification status

Implementation commits:
- `36077a57321a7c0f756eeac95033d3196beb684f` — explicit currency helper.
- `26c28081ff28a747a849ede5e6b27911bf65024d` — journal route no longer defaults to SAR.
- `e1bf95a1224da702e74c77c1b05adf1f338672aa` — focused currency tests.

Tests are intentionally grouped after implementation, per the execution instruction. Record actual CI/test outcomes here only after they have run; do not infer success from workflow configuration.
