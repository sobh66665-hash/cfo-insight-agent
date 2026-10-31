from datetime import date
from decimal import Decimal

import pytest

from app.accounting_core import (
    Account,
    AccountType,
    AccountingValidationError,
    EntryStatus,
    FiscalPeriod,
    JournalEntry,
    JournalLine,
    validate_journal_entry,
)


@pytest.fixture
def accounts():
    return {
        "cash": Account("cash", "1000", "Cash", AccountType.ASSET),
        "revenue": Account("revenue", "4000", "Revenue", AccountType.REVENUE),
        "header": Account("header", "100", "Assets", AccountType.ASSET, postable=False),
        "inactive": Account("inactive", "1010", "Old cash", AccountType.ASSET, active=False),
        "control": Account("control", "1100", "Receivables control", AccountType.ASSET, control_account=True),
    }


@pytest.fixture
def period():
    return FiscalPeriod(date(2026, 1, 1), date(2026, 12, 31), is_open=True)


def make_entry(lines, **overrides):
    values = {
        "id": "JE-001",
        "company_id": "company-1",
        "entry_date": date(2026, 10, 29),
        "currency": "SAR",
        "lines": tuple(lines),
        "status": EntryStatus.DRAFT,
    }
    values.update(overrides)
    return JournalEntry(**values)


def test_accepts_balanced_entry_with_decimal_amounts(accounts, period):
    result = validate_journal_entry(
        make_entry([
            JournalLine("cash", debit=Decimal("100.00")),
            JournalLine("revenue", credit=Decimal("100.00")),
        ]),
        accounts,
        period,
    )
    assert result.total_debit == Decimal("100.00")
    assert result.total_credit == Decimal("100.00")
    assert result.line_count == 2
    assert result.currency == "SAR"


def test_rejects_unbalanced_entry(accounts, period):
    with pytest.raises(AccountingValidationError, match="unbalanced"):
        validate_journal_entry(
            make_entry([
                JournalLine("cash", debit="100"),
                JournalLine("revenue", credit="99"),
            ]),
            accounts,
            period,
        )


@pytest.mark.parametrize("line", [
    JournalLine("cash", debit="-1"),
    JournalLine("cash", debit="10", credit="10"),
    JournalLine("cash", debit="0", credit="0"),
])
def test_rejects_invalid_line_amounts(accounts, period, line):
    with pytest.raises(AccountingValidationError):
        validate_journal_entry(make_entry([line, JournalLine("revenue", credit="1")]), accounts, period)


def test_rejects_missing_or_inactive_or_non_postable_accounts(accounts, period):
    for account_id in ("missing", "inactive", "header", "control"):
        with pytest.raises(AccountingValidationError):
            validate_journal_entry(
                make_entry([
                    JournalLine(account_id, debit="10"),
                    JournalLine("revenue", credit="10"),
                ]),
                accounts,
                period,
            )


def test_rejects_closed_period(accounts):
    closed = FiscalPeriod(date(2026, 1, 1), date(2026, 12, 31), is_open=False)
    with pytest.raises(AccountingValidationError, match="closed"):
        validate_journal_entry(
            make_entry([JournalLine("cash", debit="10"), JournalLine("revenue", credit="10")]),
            accounts,
            closed,
        )


def test_rejects_date_outside_period(accounts, period):
    with pytest.raises(AccountingValidationError, match="outside"):
        validate_journal_entry(
            make_entry(
                [JournalLine("cash", debit="10"), JournalLine("revenue", credit="10")],
                entry_date=date(2027, 1, 1),
            ),
            accounts,
            period,
        )


def test_rejects_already_posted_entry(accounts, period):
    with pytest.raises(AccountingValidationError, match="cannot be validated"):
        validate_journal_entry(
            make_entry(
                [JournalLine("cash", debit="10"), JournalLine("revenue", credit="10")],
                status=EntryStatus.POSTED,
            ),
            accounts,
            period,
        )


def test_rejects_duplicate_lines(accounts, period):
    with pytest.raises(AccountingValidationError, match="duplicate"):
        validate_journal_entry(
            make_entry([
                JournalLine("cash", debit="10", description="Cash"),
                JournalLine("cash", debit="10", description="Cash"),
                JournalLine("revenue", credit="20"),
            ]),
            accounts,
            period,
        )


def test_rejects_invalid_currency(accounts, period):
    with pytest.raises(AccountingValidationError, match="Currency"):
        validate_journal_entry(
            make_entry([
                JournalLine("cash", debit="10"),
                JournalLine("revenue", credit="10"),
            ], currency="Saudi Riyal"),
            accounts,
            period,
        )


def test_require_currency_accepts_explicit_three_letter_code():
    from app.accounting_core import require_currency
    assert require_currency(" sar ") == "SAR"


@pytest.mark.parametrize("currency", [None, "", "  ", "SAR1", "Saudi Riyal", "أ.ج"])
def test_require_currency_rejects_missing_or_invalid_code(currency):
    from app.accounting_core import require_currency
    with pytest.raises(AccountingValidationError):
        require_currency(currency)
