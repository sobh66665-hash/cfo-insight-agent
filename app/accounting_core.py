"""Deterministic double-entry accounting domain rules.

This module is an isolated first implementation slice. It is not yet wired to
HTTP routes or persistent SQLAlchemy models, and it must not be treated as a
production ledger.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from enum import StrEnum

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


class AccountingValidationError(ValueError):
    """Raised when a journal entry violates a domain rule."""


class AccountType(StrEnum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class EntryStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    POSTED = "posted"
    REVERSED = "reversed"


@dataclass(frozen=True)
class Account:
    id: str
    code: str
    name: str
    account_type: AccountType
    active: bool = True
    postable: bool = True
    control_account: bool = False


@dataclass(frozen=True)
class JournalLine:
    account_id: str
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    description: str = ""

    def normalized_amounts(self) -> tuple[Decimal, Decimal]:
        debit = to_money(self.debit)
        credit = to_money(self.credit)
        if debit < ZERO or credit < ZERO:
            raise AccountingValidationError("Debit and credit amounts cannot be negative.")
        if (debit > ZERO) == (credit > ZERO):
            raise AccountingValidationError(
                "Each journal line must contain either a positive debit or a positive credit, not both."
            )
        return debit, credit


@dataclass(frozen=True)
class FiscalPeriod:
    start_date: date
    end_date: date
    is_open: bool = True

    def contains(self, transaction_date: date) -> bool:
        return self.start_date <= transaction_date <= self.end_date


@dataclass(frozen=True)
class JournalEntry:
    id: str
    company_id: str
    entry_date: date
    currency: str
    lines: tuple[JournalLine, ...]
    status: EntryStatus = EntryStatus.DRAFT
    source_document_id: str | None = None


@dataclass(frozen=True)
class ValidatedJournal:
    entry_id: str
    company_id: str
    entry_date: date
    currency: str
    total_debit: Decimal
    total_credit: Decimal
    line_count: int


def to_money(value: Decimal | str | int) -> Decimal:
    """Parse and quantize money without binary floating-point arithmetic."""
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
        if not amount.is_finite():
            raise AccountingValidationError("Amounts must be finite numbers.")
        return amount.quantize(CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        if isinstance(exc, AccountingValidationError):
            raise
        raise AccountingValidationError("Amount is not a valid decimal value.") from exc


def require_currency(currency: str | None) -> str:
    """Require an explicitly configured three-letter currency; never guess a default."""
    if not isinstance(currency, str):
        raise AccountingValidationError("Client currency is not configured. Set the client's currency before creating journal entries.")
    normalized = currency.strip().upper()
    if len(normalized) != 3 or not normalized.isascii() or not normalized.isalpha():
        raise AccountingValidationError("Client currency must be a valid three-letter currency code.")
    return normalized


def validate_journal_entry(
    entry: JournalEntry,
    accounts: dict[str, Account],
    period: FiscalPeriod,
) -> ValidatedJournal:
    """Validate a draft journal against a supplied company-scoped account map.

    The caller must ensure that accounts contains only accounts belonging to
    entry.company_id. This function does not establish access control or persist
    or post the entry.
    """
    if not entry.id.strip() or not entry.company_id.strip():
        raise AccountingValidationError("Entry ID and company ID are required.")
    if not entry.currency or len(entry.currency) != 3 or not entry.currency.isascii() or not entry.currency.isalpha():
        raise AccountingValidationError("Currency must be a three-letter ISO-style code.")
    if not period.is_open:
        raise AccountingValidationError("Cannot post into a closed accounting period.")
    if not period.contains(entry.entry_date):
        raise AccountingValidationError("Entry date falls outside the selected accounting period.")
    if entry.status in (EntryStatus.POSTED, EntryStatus.REVERSED):
        raise AccountingValidationError("Posted or reversed entries cannot be validated as new postings.")
    if len(entry.lines) < 2:
        raise AccountingValidationError("A journal entry must contain at least two lines.")

    total_debit = ZERO
    total_credit = ZERO
    seen_line_keys: set[tuple[str, Decimal, Decimal, str]] = set()

    for line_number, line in enumerate(entry.lines, start=1):
        if not line.account_id:
            raise AccountingValidationError(f"Line {line_number}: account is required.")
        account = accounts.get(line.account_id)
        if account is None:
            raise AccountingValidationError(f"Line {line_number}: account is missing or not accessible.")
        if not account.active:
            raise AccountingValidationError(f"Line {line_number}: account is inactive.")
        if not account.postable:
            raise AccountingValidationError(f"Line {line_number}: account is a header and cannot receive postings.")
        if account.control_account:
            raise AccountingValidationError(f"Line {line_number}: manual posting to a control account is not allowed.")

        debit, credit = line.normalized_amounts()
        key = (line.account_id, debit, credit, line.description.strip())
        if key in seen_line_keys:
            raise AccountingValidationError(f"Line {line_number}: duplicate journal line detected.")
        seen_line_keys.add(key)
        total_debit += debit
        total_credit += credit

    total_debit = to_money(total_debit)
    total_credit = to_money(total_credit)
    if total_debit <= ZERO or total_credit <= ZERO:
        raise AccountingValidationError("Journal entry must contain both debit and credit totals.")
    if total_debit != total_credit:
        raise AccountingValidationError(
            f"Journal entry is unbalanced: debit {total_debit} != credit {total_credit}."
        )

    return ValidatedJournal(
        entry_id=entry.id,
        company_id=entry.company_id,
        entry_date=entry.entry_date,
        currency=entry.currency.upper(),
        total_debit=total_debit,
        total_credit=total_credit,
        line_count=len(entry.lines),
    )
