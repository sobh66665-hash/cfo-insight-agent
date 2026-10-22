from datetime import date
from app.analytics import analyze_rows, parse_csv
def test_monthly_margin_and_expense_change_are_deterministic():
    headers = ["date", "revenue", "cost", "expenses", "currency"]
    rows = [{"date":"2026-01-15","revenue":"1000.00","cost":"600","expenses":"100","currency":"USD"},{"date":"2026-02-15","revenue":"1200","cost":"660","expenses":"130","currency":"USD"}]
    result = analyze_rows(rows, headers, {"date":"date","revenue":"revenue","cost_of_sales":"cost","operating_expenses":"expenses","currency":"currency"}, "USD", as_of=date(2026,3,1))
    assert result["errors"] == []
    assert result["monthly"][0]["gross_profit"] == "400.00"
    assert result["monthly"][0]["gross_margin_pct"] == "40.00"
    assert result["monthly"][0]["source_row_numbers"] == [2]
    assert result["monthly"][1]["gross_profit"] == "540.00"
    assert result["monthly"][1]["gross_margin_pct"] == "45.00"
    assert result["monthly"][1]["expense_change_pct"] == "30.00"
    expense_signal = next(s for s in result["signals"] if s["type"] == "expense_increase")
    assert expense_signal["source_rows"] == [3, 2]
def test_zero_revenue_margin_is_undefined_not_division_by_zero():
    headers=["date","revenue","cost","currency"]; rows=[{"date":"2026-01-01","revenue":"0","cost":"0","currency":"USD"}]
    result=analyze_rows(rows,headers,{"date":"date","revenue":"revenue","cost_of_sales":"cost","currency":"currency"},"USD",as_of=date(2026,1,2))
    assert result["errors"] == [] and result["monthly"][0]["gross_margin_pct"] is None
def test_overdue_receivable_signal_requires_unpaid_past_due_invoice():
    headers=["date","revenue","cost","due","paid","amount","currency"]
    rows=[{"date":"2026-01-01","revenue":"100","cost":"50","due":"2026-01-10","paid":"","amount":"25","currency":"USD"}]
    mapping={"date":"date","revenue":"revenue","cost_of_sales":"cost","invoice_due_date":"due","invoice_paid_date":"paid","receivable_amount":"amount","currency":"currency"}
    result=analyze_rows(rows,headers,mapping,"USD",as_of=date(2026,2,1))
    overdue = next(s for s in result["signals"] if s["type"] == "overdue_receivables")
    assert "25.00" in overdue["detail"] and overdue["source_rows"] == [2]
def test_mixed_currency_blocks_combined_analysis():
    headers=["date","revenue","cost","currency"]
    rows=[{"date":"2026-01-01","revenue":"100","cost":"50","currency":"USD"},{"date":"2026-02-01","revenue":"100","cost":"50","currency":"SAR"}]
    result=analyze_rows(rows,headers,{"date":"date","revenue":"revenue","cost_of_sales":"cost","currency":"currency"},None,as_of=date(2026,3,1))
    assert any("Multiple currencies" in e for e in result["errors"])
def test_csv_parser_reports_duplicate_headers_and_row_overflow():
    parsed=parse_csv(b"date,revenue,Revenue\n2026-01-01,100,90\n",max_rows=10)
    assert any("duplicate" in e.lower() for e in parsed.errors)
    parsed=parse_csv(b"date,revenue\n2026-01-01,100\n2026-01-02,200\n",max_rows=1)
    assert any("exceeds" in e.lower() for e in parsed.errors)
def test_invalid_decimal_and_date_are_not_silently_coerced():
    headers=["date","revenue","cost","currency"]; rows=[{"date":"not-a-date","revenue":"N/A","cost":"50","currency":"USD"}]
    result=analyze_rows(rows,headers,{"date":"date","revenue":"revenue","cost_of_sales":"cost","currency":"currency"},"USD",as_of=date(2026,3,1))
    assert any("invalid date" in e for e in result["errors"])
    assert any("invalid decimal" in e for e in result["errors"])
def test_ambiguous_decimal_comma_is_rejected_not_silently_reinterpreted():
    headers=["date","revenue","cost","currency"]; rows=[{"date":"2026-01-01","revenue":"1,5","cost":"0","currency":"USD"}]
    result=analyze_rows(rows,headers,{"date":"date","revenue":"revenue","cost_of_sales":"cost","currency":"currency"},"USD",as_of=date(2026,2,1))
    assert any("invalid decimal" in e for e in result["errors"])
def test_valid_thousands_separator_is_parsed_as_decimal():
    headers=["date","revenue","cost","currency"]; rows=[{"date":"2026-01-01","revenue":"1,250.50","cost":"500.25","currency":"USD"}]
    result=analyze_rows(rows,headers,{"date":"date","revenue":"revenue","cost_of_sales":"cost","currency":"currency"},"USD",as_of=date(2026,2,1))
    assert result["errors"] == [] and result["monthly"][0]["revenue"] == "1250.50"
