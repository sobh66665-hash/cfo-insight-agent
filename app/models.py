from __future__ import annotations
from datetime import date, datetime, timezone
from sqlalchemy import Date, DateTime, ForeignKey, ForeignKeyConstraint, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base
def utc_now() -> datetime:
    return datetime.now(timezone.utc)
class Office(Base):
    __tablename__ = "offices"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    users: Mapped[list["User"]] = relationship(back_populates="office")
    clients: Mapped[list["Client"]] = relationship(back_populates="office")
class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("id", "office_id", name="uq_users_id_office"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id", ondelete="CASCADE"), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False, default="accountant")
    office: Mapped[Office] = relationship(back_populates="users")
class Client(Base):
    __tablename__ = "clients"
    __table_args__ = (UniqueConstraint("id", "office_id", name="uq_clients_id_office"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    office_id: Mapped[int] = mapped_column(ForeignKey("offices.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    business_activity: Mapped[str | None] = mapped_column(String(200), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    fiscal_year_start_month: Mapped[int | None] = mapped_column(Integer, nullable=True)
    owner_goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    office: Mapped[Office] = relationship(back_populates="clients")
    context_entries: Mapped[list["ClientContextEntry"]] = relationship(back_populates="client", cascade="all, delete-orphan")
class ClientContextEntry(Base):
    __tablename__ = "client_context_entries"
    __table_args__ = (ForeignKeyConstraint(["client_id", "office_id"], ["clients.id", "clients.office_id"], ondelete="CASCADE"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    office_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    client: Mapped[Client] = relationship(back_populates="context_entries")

# Initial accounting ledger persistence models. These models define schema only;
# posting workflows and migrations still require separate implementation.
from decimal import Decimal
from sqlalchemy import CheckConstraint, Numeric


class ChartAccount(Base):
    __tablename__ = "chart_accounts"
    __table_args__ = (
        UniqueConstraint("id", "client_id", name="uq_chart_accounts_id_client"),
        UniqueConstraint("client_id", "code", name="uq_chart_accounts_client_code"),
        ForeignKeyConstraint(["client_id", "office_id"], ["clients.id", "clients.office_id"], ondelete="CASCADE"),
        ForeignKeyConstraint(["parent_id", "client_id"], ["chart_accounts.id", "chart_accounts.client_id"]),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    office_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    account_type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_postable: Mapped[bool] = mapped_column(default=True, nullable=False)
    is_control_account: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class JournalEntryRecord(Base):
    __tablename__ = "journal_entries"
    __table_args__ = (
        UniqueConstraint("id", "client_id", name="uq_journal_entries_id_client"),
        UniqueConstraint("client_id", "entry_number", name="uq_journal_entries_client_number"),
        ForeignKeyConstraint(["client_id", "office_id"], ["clients.id", "clients.office_id"], ondelete="CASCADE"),
        CheckConstraint("status IN ('draft', 'submitted', 'approved', 'posted', 'reversed')", name="ck_journal_entries_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    office_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    entry_number: Mapped[str] = mapped_column(String(60), nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft", index=True)
    source_document_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_by_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class JournalLineRecord(Base):
    __tablename__ = "journal_lines"
    __table_args__ = (
        ForeignKeyConstraint(["journal_entry_id", "client_id"], ["journal_entries.id", "journal_entries.client_id"], ondelete="CASCADE"),
        ForeignKeyConstraint(["account_id", "client_id"], ["chart_accounts.id", "chart_accounts.client_id"]),
        CheckConstraint("debit_amount >= 0 AND credit_amount >= 0", name="ck_journal_lines_nonnegative"),
        CheckConstraint(
            "(debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0)",
            name="ck_journal_lines_one_side",
        ),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    journal_entry_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    client_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    account_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    debit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    credit_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
