# CFO Insight workspace and delegated-access model

**Status:** Internal-review design and service-level implementation; not yet wired into every web route.

## Identity and membership

One user identity may have active memberships in multiple workspaces. Each membership has an independent role and status. The legacy single-office field remains during migration and must not be treated as the final identity-to-workspace relationship.

## Roles

- `owner`: workspace ownership and full workspace administration.
- `admin`: workspace administration within granted authority.
- `analyst`: view, import, analyze, and prepare draft analyses.
- `reviewer`: view and independently review/approve eligible analyses.
- `viewer`: read-only access.

A production policy must define whether owners/admins may approve reports they did not author, and whether separation-of-duties needs to be stricter for selected report types.

## Accounting-firm access

A company workspace's active owner/admin explicitly grants access to an active accounting-firm workspace. The grant specifies company, firm, scope, status, granting actor, optional expiry, and revocation time. Firm users need both an active firm membership and a live grant. Grant scopes are limited to:

- `read_only`
- `read_import_analyze`
- `read_import_analyze_draft`

Delegated firms cannot approve official reports under this model. A grant expiry is optional; revocation must deny new access immediately. Historical grants and audit events remain for traceability according to their retention policies.

## Service-layer rules

- Every company data operation must check company membership or an active, unexpired grant for the requested action.
- Company roles are action-limited; viewers cannot import or analyze.
- Grant creation and revocation require an active company owner/admin. The firm cannot self-grant access.
- A reviewer must be a company-workspace owner/admin/reviewer and must differ from the analysis author.
- Authorization must be checked on every relevant request, including downloads, exports, background jobs, and report actions. Hiding a UI link is not authorization.

## Production blockers

The existing UI routes still use legacy office scoping. Before enabling this model, migrate users and clients to workspaces, wire authorization checks into every route and background job, test session/workspace switching, define membership revocation/session behavior, and complete a threat-model review.
