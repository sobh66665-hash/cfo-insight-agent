from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AnalysisRun,
    ApprovedReport,
    AuditEvent,
    ClientAccessGrant,
    Company,
    ReportReview,
    Workspace,
    WorkspaceMembership,
)

AccessAction = Literal["view", "import", "analyze", "create_draft"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def active_membership(
    db: Session, user_id: int, workspace_id: int
) -> WorkspaceMembership | None:
    return db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.workspace_id == workspace_id,
            WorkspaceMembership.status == "active",
        )
    )


def company_role(db: Session, user_id: int, company: Company) -> str | None:
    membership = active_membership(db, user_id, company.workspace_id)
    return membership.role if membership else None


def can_access_company(
    db: Session,
    *,
    user_id: int,
    company_id: int,
    action: AccessAction = "view",
    now: datetime | None = None,
) -> bool:
    """Check company membership or a live, narrowly-scoped accounting-firm grant."""
    company = db.get(Company, company_id)
    if company is None:
        return False

    company_membership = active_membership(db, user_id, company.workspace_id)
    if company_membership:
        role_actions = {
            "owner": {"view", "import", "analyze", "create_draft"},
            "admin": {"view", "import", "analyze", "create_draft"},
            "analyst": {"view", "import", "analyze", "create_draft"},
            "reviewer": {"view"},
            "viewer": {"view"},
        }
        return action in role_actions.get(company_membership.role, set())

    current_time = now or utc_now()
    required_scopes = {
        "view": {"read_only", "read_import_analyze", "read_import_analyze_draft"},
        "import": {"read_import_analyze", "read_import_analyze_draft"},
        "analyze": {"read_import_analyze", "read_import_analyze_draft"},
        "create_draft": {"read_import_analyze_draft"},
    }
    grants = db.scalars(
        select(ClientAccessGrant).where(
            ClientAccessGrant.company_id == company_id,
            ClientAccessGrant.status == "active",
            ClientAccessGrant.scope.in_(required_scopes[action]),
        )
    ).all()
    for grant in grants:
        firm = db.get(Workspace, grant.firm_workspace_id)
        if firm is None or firm.kind != "accounting_firm" or firm.status != "active":
            continue
        if grant.expires_at is not None:
            expiry = grant.expires_at
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
            if expiry <= current_time:
                continue
        firm_membership = active_membership(db, user_id, firm.id)
        if firm_membership:
            role_actions = {
                "owner": {"view", "import", "analyze", "create_draft"},
                "admin": {"view", "import", "analyze", "create_draft"},
                "analyst": {"view", "import", "analyze", "create_draft"},
                "reviewer": {"view"},
                "viewer": {"view"},
            }
            if action in role_actions.get(firm_membership.role, set()):
                return True
    return False


def can_approve_analysis(db: Session, *, user_id: int, analysis_run_id: int) -> bool:
    """Only a company-workspace reviewer/admin may approve; the author cannot self-approve."""
    analysis = db.get(AnalysisRun, analysis_run_id)
    if analysis is None or analysis.created_by_user_id == user_id:
        return False
    company = db.get(Company, analysis.company_id)
    if company is None:
        return False
    role = company_role(db, user_id, company)
    return role in {"owner", "admin", "reviewer"}


def create_client_access_grant(
    db: Session,
    *,
    firm_workspace_id: int,
    company_id: int,
    granted_by_user_id: int,
    scope: str,
    expires_at: datetime | None = None,
) -> ClientAccessGrant:
    """Create a grant only when an active company owner/admin explicitly grants it."""
    company = db.get(Company, company_id)
    firm = db.get(Workspace, firm_workspace_id)
    if company is None or firm is None:
        raise ValueError("Company or accounting-firm workspace does not exist.")
    if firm.kind != "accounting_firm" or firm.status != "active":
        raise ValueError("Grant recipient must be an active accounting-firm workspace.")
    if company.workspace_id == firm_workspace_id:
        raise ValueError("A company cannot delegate access to its own workspace.")
    if company_role(db, granted_by_user_id, company) not in {"owner", "admin"}:
        raise PermissionError("Only an active company owner/admin may grant client access.")
    if scope not in {"read_only", "read_import_analyze", "read_import_analyze_draft"}:
        raise ValueError("Unsupported grant scope.")
    if expires_at is not None:
        current_time = utc_now()
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= current_time:
            raise ValueError("Grant expiry must be in the future.")

    existing = db.scalar(
        select(ClientAccessGrant).where(
            ClientAccessGrant.firm_workspace_id == firm_workspace_id,
            ClientAccessGrant.company_id == company_id,
            ClientAccessGrant.status == "active",
        )
    )
    if existing is not None:
        raise ValueError("An active grant already exists for this firm and company.")

    grant = ClientAccessGrant(
        firm_workspace_id=firm_workspace_id,
        company_id=company_id,
        granted_by_user_id=granted_by_user_id,
        scope=scope,
        status="active",
        expires_at=expires_at,
    )
    db.add(grant)
    db.flush()
    db.add(
        AuditEvent(
            workspace_id=company.workspace_id,
            actor_user_id=granted_by_user_id,
            event_type="client_access_granted",
            entity_type="client_access_grant",
            entity_id=str(grant.id),
            outcome="success",
            metadata_json='{"scope":"' + scope + '"}',
        )
    )
    return grant


def revoke_client_access_grant(
    db: Session, *, grant_id: int, revoked_by_user_id: int
) -> ClientAccessGrant:
    """Revoke immediately; company owner/admin only. Keep the historical grant row."""
    grant = db.get(ClientAccessGrant, grant_id)
    if grant is None:
        raise ValueError("Grant does not exist.")
    company = db.get(Company, grant.company_id)
    if company is None or company_role(db, revoked_by_user_id, company) not in {"owner", "admin"}:
        raise PermissionError("Only an active company owner/admin may revoke this grant.")
    if grant.status != "active":
        return grant
    grant.status = "revoked"
    grant.revoked_at = utc_now()
    db.add(
        AuditEvent(
            workspace_id=company.workspace_id,
            actor_user_id=revoked_by_user_id,
            event_type="client_access_revoked",
            entity_type="client_access_grant",
            entity_id=str(grant.id),
            outcome="success",
            metadata_json="{}",
        )
    )
    return grant


def record_review(
    db: Session,
    *,
    analysis_run_id: int,
    reviewer_user_id: int,
    decision: str,
    comments: str | None = None,
) -> ReportReview:
    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be approved or rejected.")
    if not can_approve_analysis(db, user_id=reviewer_user_id, analysis_run_id=analysis_run_id):
        raise PermissionError("Reviewer is not authorized or may not approve their own analysis.")
    analysis = db.get(AnalysisRun, analysis_run_id)
    if analysis.status in {"approved", "rejected", "superseded"}:
        raise ValueError("This analysis version is closed; create a new version for further review.")
    review = ReportReview(
        analysis_run_id=analysis_run_id,
        reviewer_user_id=reviewer_user_id,
        decision=decision,
        comments=comments,
    )
    db.add(review)
    analysis.status = decision
    if decision == "approved":
        db.add(
            ApprovedReport(
                analysis_run_id=analysis_run_id,
                reviewer_user_id=reviewer_user_id,
            )
        )
    db.add(
        AuditEvent(
            workspace_id=db.get(Company, analysis.company_id).workspace_id,
            actor_user_id=reviewer_user_id,
            event_type="analysis_reviewed",
            entity_type="analysis_run",
            entity_id=str(analysis_run_id),
            outcome="success",
            metadata_json='{"decision":"' + decision + '"}',
        )
    )
    return review
