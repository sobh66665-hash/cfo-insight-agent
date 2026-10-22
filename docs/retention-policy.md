# CFO Insight data retention policy

**Status:** Approved product-design defaults for internal review; not yet enforced by scheduled jobs and not a statement of legal compliance.

## Approved defaults

- Export grace after subscription end: 30 days.
- Delete eligible operational data by 90 days after subscription end.
- Backup expiry: 35 days from each backup's creation time.
- Audit-event retention: configurable according to country and client requirements; no universal default is set.
- Client access grants have an optional expiry timestamp and can be revoked immediately by an authorized company representative.

## Scope and safeguards

The policy covers imported financial rows, import metadata, validation issues, analysis drafts, and temporary exports where there is no longer a valid purpose to retain them. Approved reports, audit events, grant history, and deletion evidence have separate retention decisions and must not be erased automatically just because a subscription ends.

A documented legal hold or other approved retention exception blocks deletion only for the applicable records and period. The hold must identify an authorized decision-maker, reason, scope, and review/expiry point.

Deletion events record the actor, target type and identifier where appropriate, reason, timestamps, and outcome. Audit metadata must not contain passwords, session secrets, full financial rows, or other unnecessary sensitive data.

Backup expiry must be measured from backup creation. Restore procedures must re-apply still-valid deletion requests before restored data is exposed to users. Deleting a primary database row does not imply immediate deletion from backups.

## Implementation gates

Before production, implement and test an idempotent retention worker, retry and failure handling, legal-hold enforcement, secure export expiry, backup lifecycle controls, restore-and-reapply-deletions, and per-country policy selection. Do not claim deletion is complete until the system has evidence for the relevant primary data, derived data, temporary exports, and backup lifecycle.

## Non-goals

This policy does not replace legal review for each market, define statutory accounting record retention, or authorize tax/legal advice. These defaults must be reviewed against applicable obligations before real customer data is onboarded.
