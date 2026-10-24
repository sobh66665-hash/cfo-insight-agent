from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.authorization import (
    can_access_company,
    can_approve_analysis,
    create_client_access_grant,
    record_review,
    revoke_client_access_grant,
)
from app.db import Base
from app.models import (
    AnalysisRun,
    ApprovedReport,
    AuditEvent,
    Company,
    Office,
    User,
    Workspace,
    WorkspaceMembership,
)
from app.retention import backup_expiry, retention_deadlines
from app.security import hash_password


@pytest.fixture()
def governance_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        office = Office(name="Legacy office")
        db.add(office)
        db.flush()
        owner = User(
            office_id=office.id,
            email="owner@example.test",
            password_hash=hash_password("synthetic-password-owner"),
            role="office_admin",
        )
        reviewer = User(
            office_id=office.id,
            email="reviewer@example.test",
            password_hash=hash_password("synthetic-password-reviewer"),
            role="accountant",
        )
        analyst = User(
            office_id=office.id,
            email="analyst@example.test",
            password_hash=hash_password("synthetic-password-analyst"),
            role="accountant",
        )
        firm_user = User(
            office_id=office.id,
            email="firm@example.test",
            password_hash=hash_password("synthetic-password-firm"),
            role="accountant",
        )
        viewer = User(
            office_id=office.id,
            email="viewer@example.test",
            password_hash=hash_password("synthetic-password-viewer"),
            role="accountant",
        )
        db.add_all([owner, reviewer, analyst, firm_user, viewer])
        db.flush()

        company_ws = Workspace(name="Synthetic Company", kind="company", status="active")
        firm_ws = Workspace(name="Synthetic Accounting Firm", kind="accounting_firm", status="active")
        second_ws = Workspace(name="Second Company", kind="company", status="active")
        db.add_all([company_ws, firm_ws, second_ws])
        db.flush()
        db.add_all([
            WorkspaceMembership(workspace_id=company_ws.id, user_id=owner.id, role="owner", status="active"),
            WorkspaceMembership(workspace_id=company_ws.id, user_id=reviewer.id, role="reviewer", status="active"),
            WorkspaceMembership(workspace_id=company_ws.id, user_id=analyst.id, role="analyst", status="active"),
            WorkspaceMembership(workspace_id=company_ws.id, user_id=viewer.id, role="viewer", status="active"),
            WorkspaceMembership(workspace_id=firm_ws.id, user_id=firm_user.id, role="analyst", status="active"),
            WorkspaceMembership(workspace_id=firm_ws.id, user_id=viewer.id, role="viewer", status="active"),
            # A single login may belong to multiple workspaces.
            WorkspaceMembership(workspace_id=second_ws.id, user_id=firm_user.id, role="viewer", status="active"),
        ])
        db.flush()
        company = Company(
            workspace_id=company_ws.id,
            name="Synthetic Client",
            country_code="SA",
            reporting_currency="SAR",
        )
        db.add(company)
        db.commit()
        yield {
            "db": db,
            "owner": owner,
            "reviewer": reviewer,
            "analyst": analyst,
            "firm_user": firm_user,
            "viewer": viewer,
            "company": company,
            "company_ws": company_ws,
            "firm_ws": firm_ws,
            "second_ws": second_ws,
        }
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_one_user_can_have_memberships_in_multiple_workspaces(governance_db):
    db = governance_db["db"]
    user = governance_db["firm_user"]
    memberships = db.query(WorkspaceMembership).filter_by(user_id=user.id, status="active").all()
    assert len(memberships) == 2


def test_company_role_limits_actions(governance_db):
    db = governance_db["db"]
    company = governance_db["company"]
    viewer = governance_db["viewer"]
    analyst = governance_db["analyst"]
    assert can_access_company(db, user_id=viewer.id, company_id=company.id, action="view")
    assert not can_access_company(db, user_id=viewer.id, company_id=company.id, action="import")
    assert can_access_company(db, user_id=analyst.id, company_id=company.id, action="analyze")


def test_grant_must_be_created_by_company_owner_or_admin(governance_db):
    db = governance_db["db"]
    with pytest.raises(PermissionError):
        create_client_access_grant(
            db,
            firm_workspace_id=governance_db["firm_ws"].id,
            company_id=governance_db["company"].id,
            granted_by_user_id=governance_db["analyst"].id,
            scope="read_only",
        )


def test_grant_scope_and_revoke_take_effect_immediately(governance_db):
    db = governance_db["db"]
    company = governance_db["company"]
    firm_user = governance_db["firm_user"]
    grant = create_client_access_grant(
        db,
        firm_workspace_id=governance_db["firm_ws"].id,
        company_id=company.id,
        granted_by_user_id=governance_db["owner"].id,
        scope="read_only",
    )
    db.commit()
    assert can_access_company(db, user_id=firm_user.id, company_id=company.id, action="view")
    assert not can_access_company(db, user_id=firm_user.id, company_id=company.id, action="import")
    revoke_client_access_grant(db, grant_id=grant.id, revoked_by_user_id=governance_db["owner"].id)
    db.commit()
    assert not can_access_company(db, user_id=firm_user.id, company_id=company.id, action="view")


def test_expired_grant_is_not_authorized(governance_db):
    db = governance_db["db"]
    grant = create_client_access_grant(
        db,
        firm_workspace_id=governance_db["firm_ws"].id,
        company_id=governance_db["company"].id,
        granted_by_user_id=governance_db["owner"].id,
        scope="read_import_analyze_draft",
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    db.commit()
    assert not can_access_company(
        db,
        user_id=governance_db["firm_user"].id,
        company_id=governance_db["company"].id,
        action="view",
        now=datetime.now(timezone.utc) + timedelta(days=2),
    )


def test_author_cannot_approve_own_analysis_but_reviewer_can(governance_db):
    db = governance_db["db"]
    analysis = AnalysisRun(
        company_id=governance_db["company"].id,
        data_import_id=1,
        created_by_user_id=governance_db["analyst"].id,
        version=1,
        status="draft",
        methodology_version="test-v1",
        source_snapshot_hash="a" * 64,
        results_json="{}",
    )
    # Create a valid import so the foreign key is satisfied.
    from app.models import DataImport
    data_import = DataImport(
        company_id=governance_db["company"].id,
        uploaded_by_user_id=governance_db["analyst"].id,
        original_filename="synthetic.csv",
        sha256="b" * 64,
        status="imported",
        row_count=1,
    )
    db.add(data_import)
    db.flush()
    analysis.data_import_id = data_import.id
    db.add(analysis)
    db.commit()
    assert not can_approve_analysis(db, user_id=governance_db["analyst"].id, analysis_run_id=analysis.id)
    assert can_approve_analysis(db, user_id=governance_db["reviewer"].id, analysis_run_id=analysis.id)
    with pytest.raises(PermissionError):
        record_review(
            db,
            analysis_run_id=analysis.id,
            reviewer_user_id=governance_db["analyst"].id,
            decision="approved",
        )


def test_retention_deadlines_follow_approved_days():
    ended = datetime(2026, 1, 1, tzinfo=timezone.utc)
    deadlines = retention_deadlines(ended)
    assert deadlines.export_until == ended + timedelta(days=30)
    assert deadlines.delete_by == ended + timedelta(days=90)
    assert backup_expiry(ended) == ended + timedelta(days=35)


def test_retention_rejects_negative_periods():
    with pytest.raises(ValueError):
        retention_deadlines(datetime.now(timezone.utc), export_grace_days=-1)
    with pytest.raises(ValueError):
        backup_expiry(datetime.now(timezone.utc), retention_days=-1)


def test_financial_record_constraints_reject_invalid_source_row(governance_db):
    from app.models import DataImport, FinancialRecord

    db = governance_db["db"]
    data_import = DataImport(
        company_id=governance_db["company"].id,
        uploaded_by_user_id=governance_db["analyst"].id,
        original_filename="synthetic.csv",
        sha256="c" * 64,
        status="imported",
        row_count=1,
    )
    db.add(data_import)
    db.flush()
    row = FinancialRecord(
        company_id=governance_db["company"].id,
        data_import_id=data_import.id,
        source_row_number=0,
        transaction_date=datetime(2026, 1, 1).date(),
        revenue=0,
        cost_of_sales=0,
        currency="SAR",
    )
    db.add(row)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_firm_membership_role_caps_even_a_broad_grant(governance_db):
    db = governance_db["db"]
    create_client_access_grant(
        db,
        firm_workspace_id=governance_db["firm_ws"].id,
        company_id=governance_db["company"].id,
        granted_by_user_id=governance_db["owner"].id,
        scope="read_import_analyze_draft",
    )
    db.commit()
    assert can_access_company(
        db,
        user_id=governance_db["viewer"].id,
        company_id=governance_db["company"].id,
        action="view",
    )
    assert not can_access_company(
        db,
        user_id=governance_db["viewer"].id,
        company_id=governance_db["company"].id,
        action="import",
    )


def test_successful_independent_approval_is_durable_and_audited(governance_db):
    from app.models import DataImport

    db = governance_db["db"]
    data_import = DataImport(
        company_id=governance_db["company"].id,
        uploaded_by_user_id=governance_db["analyst"].id,
        original_filename="synthetic.csv",
        sha256="d" * 64,
        status="imported",
        row_count=1,
    )
    db.add(data_import)
    db.flush()
    analysis = AnalysisRun(
        company_id=governance_db["company"].id,
        data_import_id=data_import.id,
        created_by_user_id=governance_db["analyst"].id,
        version=1,
        status="in_review",
        methodology_version="test-v1",
        source_snapshot_hash="e" * 64,
        results_json="{}",
    )
    db.add(analysis)
    db.flush()
    record_review(
        db,
        analysis_run_id=analysis.id,
        reviewer_user_id=governance_db["reviewer"].id,
        decision="approved",
        comments="Synthetic acceptance test",
    )
    db.commit()
    assert db.query(ApprovedReport).filter_by(analysis_run_id=analysis.id).count() == 1
    assert db.query(AuditEvent).filter_by(event_type="analysis_reviewed", entity_id=str(analysis.id)).count() == 1
