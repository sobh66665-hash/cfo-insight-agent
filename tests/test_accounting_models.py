from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.models import (
    ChartAccount,
    Client,
    JournalEntryRecord,
    JournalLineRecord,
    Office,
)


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as session:
        office = Office(name="Accounting Office")
        other_office = Office(name="Other Office")
        session.add_all([office, other_office])
        session.flush()
        client_a = Client(office_id=office.id, name="Company A", currency="SAR")
        client_b = Client(office_id=other_office.id, name="Company B", currency="EGP")
        session.add_all([client_a, client_b])
        session.flush()
        session.info["ids"] = {
            "office_a": office.id,
            "office_b": other_office.id,
            "client_a": client_a.id,
            "client_b": client_b.id,
        }
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_account_and_entry_can_be_created_for_same_company(db):
    ids = db.info["ids"]
    cash = ChartAccount(
        client_id=ids["client_a"], office_id=ids["office_a"],
        code="1000", name="Cash", account_type="asset",
    )
    revenue = ChartAccount(
        client_id=ids["client_a"], office_id=ids["office_a"],
        code="4000", name="Revenue", account_type="revenue",
    )
    db.add_all([cash, revenue])
    db.flush()
    entry = JournalEntryRecord(
        client_id=ids["client_a"], office_id=ids["office_a"],
        entry_number="JE-0001", entry_date=date(2026, 10, 29),
        currency="SAR", description="Synthetic test entry", status="draft",
    )
    db.add(entry)
    db.flush()
    db.add_all([
        JournalLineRecord(journal_entry_id=entry.id, client_id=ids["client_a"], account_id=cash.id, debit_amount=Decimal("10.00"), credit_amount=Decimal("0.00")),
        JournalLineRecord(journal_entry_id=entry.id, client_id=ids["client_a"], account_id=revenue.id, debit_amount=Decimal("0.00"), credit_amount=Decimal("10.00")),
    ])
    db.commit()
    assert db.query(JournalLineRecord).filter_by(journal_entry_id=entry.id).count() == 2


def test_database_rejects_cross_company_account_on_journal_line(db):
    ids = db.info["ids"]
    account_b = ChartAccount(
        client_id=ids["client_b"], office_id=ids["office_b"],
        code="1000", name="Company B cash", account_type="asset",
    )
    account_a = ChartAccount(
        client_id=ids["client_a"], office_id=ids["office_a"],
        code="1000", name="Company A cash", account_type="asset",
    )
    db.add_all([account_a, account_b])
    db.flush()
    entry = JournalEntryRecord(
        client_id=ids["client_a"], office_id=ids["office_a"],
        entry_number="JE-0001", entry_date=date(2026, 10, 29),
        currency="SAR", description="Synthetic test entry", status="draft",
    )
    db.add(entry)
    db.flush()
    db.add(JournalLineRecord(
        journal_entry_id=entry.id,
        client_id=ids["client_a"],
        account_id=account_b.id,
        debit_amount=Decimal("10.00"),
        credit_amount=Decimal("0.00"),
    ))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()


def test_database_rejects_line_with_both_debit_and_credit(db):
    ids = db.info["ids"]
    cash = ChartAccount(
        client_id=ids["client_a"], office_id=ids["office_a"],
        code="1000", name="Cash", account_type="asset",
    )
    revenue = ChartAccount(
        client_id=ids["client_a"], office_id=ids["office_a"],
        code="4000", name="Revenue", account_type="revenue",
    )
    db.add_all([cash, revenue])
    db.flush()
    entry = JournalEntryRecord(
        client_id=ids["client_a"], office_id=ids["office_a"],
        entry_number="JE-0001", entry_date=date(2026, 10, 29),
        currency="SAR", description="Synthetic test entry", status="draft",
    )
    db.add(entry)
    db.flush()
    db.add(JournalLineRecord(
        journal_entry_id=entry.id, client_id=ids["client_a"], account_id=cash.id,
        debit_amount=Decimal("10.00"), credit_amount=Decimal("10.00"),
    ))
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()
