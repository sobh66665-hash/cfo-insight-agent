from __future__ import annotations
import csv
import io
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

MONEY_QUANTUM = Decimal("0.01")
PERCENT_QUANTUM = Decimal("0.01")
EXPENSE_SPIKE_THRESHOLD_PERCENT = Decimal("20")
CANONICAL_FIELDS = ("date", "revenue", "cost_of_sales", "operating_expenses", "currency", "invoice_due_date", "invoice_paid_date", "receivable_amount")
REQUIRED_FIELDS = ("date", "revenue", "cost_of_sales")

@dataclass(frozen=True)
class CsvValidation:
    headers: list[str]
    rows: list[dict[str, str]]
    errors: list[str]
    warnings: list[str]

def decimal_value(raw: str, *, field: str, row_number: int, errors: list[str]) -> Decimal | None:
    value = (raw or "").strip()
    if not value:
        errors.append(f"Row {row_number}: missing value for {field}.")
        return None
    if not re.fullmatch(r"[+-]?(?:(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d*)?|\.\d+)", value):
        errors.append(f"Row {row_number}: invalid decimal for {field}: {raw!r}; use a period for decimals and valid comma thousands separators.")
        return None
    try:
        return Decimal(value.replace(",", ""))
    except InvalidOperation:
        errors.append(f"Row {row_number}: invalid decimal for {field}: {raw!r}.")
        return None

def parse_csv(content: bytes, max_rows: int = 5000) -> CsvValidation:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return CsvValidation([], [], ["CSV must be UTF-8 encoded."], [])
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        headers = [str(h).strip() if h is not None else "" for h in (reader.fieldnames or [])]
        if not headers or not any(headers):
            return CsvValidation([], [], ["CSV has no header row."], [])
        if any(not h for h in headers):
            errors.append("Header row contains an empty column name.")
        normalized = [h.casefold() for h in headers]
        if len(set(normalized)) != len(normalized):
            errors.append("Header row contains duplicate column names (case-insensitive).")
        rows: list[dict[str, str]] = []
        for row_number, row in enumerate(reader, start=2):
            if row_number - 1 > max_rows:
                errors.append(f"CSV exceeds the maximum of {max_rows} data rows.")
                break
            if None in row:
                errors.append(f"Row {row_number}: more values than columns.")
                continue
            cleaned = {str(k).strip(): (v or "").strip() for k, v in row.items() if k is not None}
            if not any(cleaned.values()):
                warnings.append(f"Row {row_number}: blank row ignored in preview.")
                continue
            rows.append(cleaned)
        return CsvValidation(headers, rows, errors, warnings)
    except csv.Error as exc:
        return CsvValidation([], [], [f"Could not parse CSV: {exc}"], [])

def validate_mapping(headers: list[str], mapping: dict[str, str], client_currency: str | None) -> list[str]:
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        if not mapping.get(field):
            errors.append(f"Map the required field '{field}'.")
    for field, header in mapping.items():
        if header and header not in headers:
            errors.append(f"Mapped column for '{field}' does not exist in this file.")
    selected = [v for v in mapping.values() if v]
    if len(selected) != len(set(selected)):
        errors.append("A source column is mapped to more than one field; review the mapping.")
    if mapping.get("currency") is None and not (client_currency and re.fullmatch(r"[A-Z]{3}", client_currency)):
        errors.append("Map a currency column or set the client's currency before analysis.")
    return errors

def _parse_date(raw: str, field: str, row_number: int, errors: list[str], *, optional: bool = False) -> date | None:
    value = (raw or "").strip()
    if not value and optional:
        return None
    if not value:
        errors.append(f"Row {row_number}: missing value for {field}.")
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        errors.append(f"Row {row_number}: invalid {field} date {value!r}; use YYYY-MM-DD.")
        return None

def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)
def _percent(value: Decimal) -> Decimal:
    return value.quantize(PERCENT_QUANTUM, rounding=ROUND_HALF_UP)

def analyze_rows(rows: list[dict[str, str]], headers: list[str], mapping: dict[str, str], client_currency: str | None, *, as_of: date | None = None) -> dict[str, Any]:
    errors = validate_mapping(headers, mapping, client_currency)
    warnings: list[str] = []
    if not mapping.get("operating_expenses"):
        warnings.append("Operating expenses were not mapped; expense values are shown as 0.00 and expense-change signals are unavailable.")
    if errors:
        return {"errors": errors, "warnings": warnings, "monthly": [], "signals": [], "row_count": len(rows)}
    normalized: list[dict[str, Any]] = []
    currencies: set[str] = set()
    seen_months: set[str] = set()
    for index, row in enumerate(rows, start=2):
        parsed_date = _parse_date(row.get(mapping["date"], ""), "date", index, errors)
        revenue = decimal_value(row.get(mapping["revenue"], ""), field="revenue", row_number=index, errors=errors)
        cost = decimal_value(row.get(mapping["cost_of_sales"], ""), field="cost_of_sales", row_number=index, errors=errors)
        expenses = Decimal("0")
        if mapping.get("operating_expenses"):
            raw_expenses = row.get(mapping["operating_expenses"], "")
            parsed_expenses = decimal_value(raw_expenses, field="operating_expenses", row_number=index, errors=errors)
            if parsed_expenses is not None:
                expenses = parsed_expenses
        currency = (row.get(mapping["currency"], "") if mapping.get("currency") else client_currency or "").strip().upper()
        if not re.fullmatch(r"[A-Z]{3}", currency):
            errors.append(f"Row {index}: currency must be a three-letter code; no currency was inferred.")
        currencies.add(currency)
        if client_currency and currency and currency != client_currency.upper():
            errors.append(f"Row {index}: currency {currency} differs from the client currency {client_currency.upper()}.")
        due = _parse_date(row.get(mapping["invoice_due_date"], "") if mapping.get("invoice_due_date") else "", "invoice_due_date", index, errors, optional=True)
        paid = _parse_date(row.get(mapping["invoice_paid_date"], "") if mapping.get("invoice_paid_date") else "", "invoice_paid_date", index, errors, optional=True)
        receivable = None
        if mapping.get("receivable_amount"):
            raw_receivable = row.get(mapping["receivable_amount"], "")
            if raw_receivable:
                receivable = decimal_value(raw_receivable, field="receivable_amount", row_number=index, errors=errors)
        if due and paid and paid < due:
            warnings.append(f"Row {index}: payment date precedes due date; check the source data.")
        if parsed_date and revenue is not None and cost is not None:
            normalized.append({"row": index, "date": parsed_date, "month": parsed_date.strftime("%Y-%m"), "revenue": revenue, "cost": cost, "expenses": expenses, "currency": currency, "due": due, "paid": paid, "receivable": receivable})
            seen_months.add(parsed_date.strftime("%Y-%m"))
    if len(currencies) > 1:
        errors.append("Multiple currencies were found; convert them explicitly before combining amounts.")
    if errors:
        return {"errors": errors, "warnings": warnings, "monthly": [], "signals": [], "row_count": len(rows)}
    if not normalized:
        return {"errors": ["No valid data rows were available for analysis."], "warnings": warnings, "monthly": [], "signals": [], "row_count": len(rows)}
    sorted_months = sorted(seen_months)
    if sorted_months:
        expected = set()
        year, month = map(int, sorted_months[0].split("-"))
        end_year, end_month = map(int, sorted_months[-1].split("-"))
        while (year, month) <= (end_year, end_month):
            expected.add(f"{year:04d}-{month:02d}")
            month += 1
            if month == 13:
                year, month = year + 1, 1
        missing = sorted(expected - seen_months)
        if missing:
            warnings.append("No rows found for month(s): " + ", ".join(missing) + ". Month-to-month comparisons may be incomplete.")
    buckets: dict[str, dict[str, Decimal | int]] = {}
    for item in normalized:
        bucket = buckets.setdefault(item["month"], {"revenue": Decimal("0"), "cost": Decimal("0"), "expenses": Decimal("0"), "rows": 0})
        bucket["revenue"] += item["revenue"]
        bucket["cost"] += item["cost"]
        bucket["expenses"] += item["expenses"]
        bucket["rows"] += 1
    monthly: list[dict[str, Any]] = []
    previous = None
    for month in sorted(buckets):
        bucket = buckets[month]
        revenue = _money(bucket["revenue"])
        cost = _money(bucket["cost"])
        expenses = _money(bucket["expenses"])
        gross_profit = _money(revenue - cost)
        margin = _percent((gross_profit / revenue) * Decimal("100")) if revenue else None
        revenue_change = _money(revenue - previous["revenue"]) if previous else None
        revenue_change_pct = _percent((revenue - previous["revenue"]) / previous["revenue"] * Decimal("100")) if previous and previous["revenue"] else None
        expense_change = _money(expenses - previous["expenses"]) if previous else None
        expense_change_pct = _percent((expenses - previous["expenses"]) / previous["expenses"] * Decimal("100")) if previous and previous["expenses"] else None
        monthly.append({"month": month, "revenue": str(revenue), "cost_of_sales": str(cost), "gross_profit": str(gross_profit), "gross_margin_pct": str(margin) if margin is not None else None, "operating_expenses": str(expenses), "revenue_change": str(revenue_change) if revenue_change is not None else None, "revenue_change_pct": str(revenue_change_pct) if revenue_change_pct is not None else None, "expense_change": str(expense_change) if expense_change is not None else None, "expense_change_pct": str(expense_change_pct) if expense_change_pct is not None else None, "source_rows": int(bucket["rows"])})
        previous = {"revenue": revenue, "expenses": expenses}
    signals: list[dict[str, str]] = []
    for month in monthly:
        pct = Decimal(month["expense_change_pct"]) if month["expense_change_pct"] is not None else None
        if pct is not None and pct >= EXPENSE_SPIKE_THRESHOLD_PERCENT:
            signals.append({"type": "expense_increase", "period": month["month"], "severity": "review", "detail": f"Operating expenses increased {pct}% versus the previous observed month (threshold: {EXPENSE_SPIKE_THRESHOLD_PERCENT}%)."})
    current_date = as_of or date.today()
    overdue = [item for item in normalized if item["due"] and item["due"] < current_date and item["paid"] is None]
    if overdue:
        total = _money(sum((item["receivable"] or Decimal("0") for item in overdue), Decimal("0")))
        if any(item["receivable"] is not None for item in overdue):
            signals.append({"type": "overdue_receivables", "period": current_date.isoformat(), "severity": "review", "detail": f"{len(overdue)} unpaid row(s) have passed their due date; reported receivable amount totals {total} in the source currency. Verify invoice-level completeness."})
        else:
            signals.append({"type": "overdue_receivables", "period": current_date.isoformat(), "severity": "review", "detail": f"{len(overdue)} unpaid row(s) have passed their due date; amounts were not mapped, so no overdue total is calculated."})
    return {"errors": [], "warnings": warnings, "monthly": monthly, "signals": signals, "row_count": len(rows), "valid_rows": len(normalized), "currency": next(iter(currencies)) if currencies else client_currency, "methodology": {"gross_profit": "revenue - cost_of_sales", "gross_margin_pct": "(gross_profit / revenue) * 100; undefined when revenue is zero", "month_change_pct": "(current_month - previous_observed_month) / previous_observed_month * 100; undefined when prior value is zero", "expense_signal_threshold_pct": str(EXPENSE_SPIKE_THRESHOLD_PERCENT), "overdue_rule": "invoice_due_date < as_of_date and invoice_paid_date is blank"}, "as_of_date": current_date.isoformat()}
