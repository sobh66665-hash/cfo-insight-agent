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
