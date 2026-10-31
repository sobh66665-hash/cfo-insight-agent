from __future__ import annotations
import secrets
from pathlib import Path
from typing import Annotated
from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from starlette.middleware.sessions import SessionMiddleware
from app.analytics import CANONICAL_FIELDS, analyze_rows, parse_csv
from app.config import APP_ENV, MAX_CSV_ROWS, MAX_UPLOAD_BYTES, SESSION_SECRET
from app.db import get_db
from app.models import Client, ClientContextEntry, User
from app.security import verify_password
from app.tenant import client_for_office, user_by_session
BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="CFO Insight Agent", version="0.1.0")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, same_site="lax", https_only=(APP_ENV == "production"), max_age=3600)
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
def csrf_for(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token
def check_csrf(request: Request, token: str) -> None:
    expected = request.session.get("csrf_token", "")
    if not expected or not secrets.compare_digest(expected, token):
        raise HTTPException(status_code=403, detail="Invalid CSRF token. Reload the page and try again.")
def current_user(request: Request, db: Session) -> User | None:
    return user_by_session(db, request.session.get("user_id"))
def require_user(request: Request, db: Session) -> User:
    user = current_user(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in.")
    return user
def render(request: Request, name: str, context: dict, status_code: int = 200) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name=name, context={**context, "csrf_token": csrf_for(request)}, status_code=status_code)
@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok", "stage": "internal-review-mvp"}
@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    if not current_user(request, db):
        return RedirectResponse("/login", status_code=303)
    return RedirectResponse("/clients", status_code=303)
@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return render(request, "login.html", {"request": request, "error": None})
@app.post("/login", response_class=HTMLResponse)
def login(request: Request, email: Annotated[str, Form()], password: Annotated[str, Form()], csrf_token: Annotated[str, Form()], db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not verify_password(password, user.password_hash):
        return render(request, "login.html", {"request": request, "error": "بيانات الدخول غير صحيحة / Invalid credentials"}, status_code=401)
    request.session.clear()
    request.session["user_id"] = user.id
    request.session["csrf_token"] = secrets.token_urlsafe(32)
    return RedirectResponse("/clients", status_code=303)
@app.post("/logout")
def logout(request: Request, csrf_token: Annotated[str, Form()]):
    check_csrf(request, csrf_token)
    request.session.clear()
    return RedirectResponse("/login", status_code=303)
@app.get("/clients", response_class=HTMLResponse)
def clients_page(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    clients = db.scalars(select(Client).where(Client.office_id == user.office_id).order_by(Client.name)).all()
    return render(request, "clients.html", {"request": request, "user": user, "clients": clients, "error": None})
@app.get("/clients/new", response_class=HTMLResponse)
def new_client_page(request: Request, db: Session = Depends(get_db)):
    user = require_user(request, db)
    return render(request, "client_new.html", {"request": request, "user": user, "error": None})
@app.post("/clients/new", response_class=HTMLResponse)
def create_client(request: Request, name: Annotated[str, Form()], business_activity: Annotated[str, Form()] = "", country: Annotated[str, Form()] = "", currency: Annotated[str, Form()] = "", fiscal_year_start_month: Annotated[str, Form()] = "", owner_goal: Annotated[str, Form()] = "", csrf_token: Annotated[str, Form()] = "", db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    name = name.strip()
    currency_value = currency.strip().upper() or None
    if not name:
        return render(request, "client_new.html", {"request": request, "user": user, "error": "اسم العميل مطلوب / Client name is required"}, status_code=422)
    if currency_value and (len(currency_value) != 3 or not currency_value.isalpha() or not currency_value.isascii()):
        return render(request, "client_new.html", {"request": request, "user": user, "error": "العملة يجب أن تكون رمزًا من 3 أحرف / Currency must be a 3-letter code"}, status_code=422)
    start_month = None
    if fiscal_year_start_month.strip():
        try:
            start_month = int(fiscal_year_start_month)
            if not 1 <= start_month <= 12:
                raise ValueError
        except ValueError:
            return render(request, "client_new.html", {"request": request, "user": user, "error": "شهر بداية السنة المالية يجب أن يكون من 1 إلى 12 / Fiscal year start month must be 1–12"}, status_code=422)
    client = Client(office_id=user.office_id, name=name, business_activity=business_activity.strip() or None, country=country.strip() or None, currency=currency_value, fiscal_year_start_month=start_month, owner_goal=owner_goal.strip() or None)
    db.add(client)
    db.commit()
    db.refresh(client)
    return RedirectResponse(f"/clients/{client.id}", status_code=303)
@app.get("/clients/{client_id}", response_class=HTMLResponse)
def client_detail(request: Request, client_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = client_for_office(db, client_id, user.office_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    client = db.scalar(select(Client).options(selectinload(Client.context_entries)).where(Client.id == client_id, Client.office_id == user.office_id))
    return render(request, "client_detail.html", {"request": request, "user": user, "client": client, "error": None})
@app.post("/clients/{client_id}/summary", response_class=HTMLResponse)
def update_summary(request: Request, client_id: int, name: Annotated[str, Form()], business_activity: Annotated[str, Form()] = "", country: Annotated[str, Form()] = "", currency: Annotated[str, Form()] = "", fiscal_year_start_month: Annotated[str, Form()] = "", owner_goal: Annotated[str, Form()] = "", csrf_token: Annotated[str, Form()] = "", db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    client = client_for_office(db, client_id, user.office_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    name = name.strip()
    currency_value = currency.strip().upper() or None
    if not name or (currency_value and (len(currency_value) != 3 or not currency_value.isalpha() or not currency_value.isascii())):
        return render(request, "client_detail.html", {"request": request, "user": user, "client": client, "error": "تحقق من الاسم ورمز العملة / Check the name and currency code"}, status_code=422)
    start_month = None
    if fiscal_year_start_month.strip():
        try:
            start_month = int(fiscal_year_start_month)
            if not 1 <= start_month <= 12:
                raise ValueError
        except ValueError:
            return render(request, "client_detail.html", {"request": request, "user": user, "client": client, "error": "شهر بداية السنة المالية يجب أن يكون من 1 إلى 12 / Fiscal year start month must be 1–12"}, status_code=422)
    client.name = name
    client.business_activity = business_activity.strip() or None
    client.country = country.strip() or None
    client.currency = currency_value
    client.fiscal_year_start_month = start_month
    client.owner_goal = owner_goal.strip() or None
    db.commit()
    return RedirectResponse(f"/clients/{client.id}", status_code=303)
@app.post("/clients/{client_id}/context")
def add_context_entry(request: Request, client_id: int, kind: Annotated[str, Form()], description: Annotated[str, Form()], occurred_on: Annotated[str, Form()] = "", csrf_token: Annotated[str, Form()] = "", db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    client = client_for_office(db, client_id, user.office_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    if kind not in {"event", "assumption"} or not description.strip():
        raise HTTPException(status_code=422, detail="Choose event or assumption and provide a description.")
    parsed_date = None
    if occurred_on.strip():
        from datetime import date
        try:
            parsed_date = date.fromisoformat(occurred_on.strip())
        except ValueError:
            raise HTTPException(status_code=422, detail="Date must use YYYY-MM-DD.")
    db.add(ClientContextEntry(client_id=client.id, office_id=user.office_id, kind=kind, description=description.strip(), occurred_on=parsed_date))
    db.commit()
    return RedirectResponse(f"/clients/{client.id}", status_code=303)
@app.get("/clients/{client_id}/import", response_class=HTMLResponse)
def import_page(request: Request, client_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = client_for_office(db, client_id, user.office_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return render(request, "import_csv.html", {"request": request, "user": user, "client": client, "result": None, "preview": None, "headers": [], "mapping_fields": CANONICAL_FIELDS, "error": None})
@app.post("/clients/{client_id}/import", response_class=HTMLResponse)
async def analyze_csv_upload(request: Request, client_id: int, file: Annotated[UploadFile, File()], date_column: Annotated[str, Form()] = "", revenue_column: Annotated[str, Form()] = "", cost_of_sales_column: Annotated[str, Form()] = "", operating_expenses_column: Annotated[str, Form()] = "", currency_column: Annotated[str, Form()] = "", invoice_due_date_column: Annotated[str, Form()] = "", invoice_paid_date_column: Annotated[str, Form()] = "", receivable_amount_column: Annotated[str, Form()] = "", csrf_token: Annotated[str, Form()] = "", db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    client = client_for_office(db, client_id, user.office_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=422, detail="Upload a .csv file. Excel files are not supported in this MVP.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File exceeds the {MAX_UPLOAD_BYTES}-byte upload limit.")
    parsed = parse_csv(content, max_rows=MAX_CSV_ROWS)
    mapping = {"date": date_column, "revenue": revenue_column, "cost_of_sales": cost_of_sales_column, "operating_expenses": operating_expenses_column, "currency": currency_column, "invoice_due_date": invoice_due_date_column, "invoice_paid_date": invoice_paid_date_column, "receivable_amount": receivable_amount_column}
    mapping = {key: value for key, value in mapping.items() if value}
    result = analyze_rows(parsed.rows, parsed.headers, mapping, client.currency) if not parsed.errors else {"errors": parsed.errors, "warnings": parsed.warnings, "monthly": [], "signals": [], "row_count": len(parsed.rows)}
    result["warnings"] = parsed.warnings + result.get("warnings", [])
    return render(request, "import_csv.html", {"request": request, "user": user, "client": client, "result": result, "preview": parsed.rows[:10], "headers": parsed.headers, "mapping_fields": CANONICAL_FIELDS, "mapping": mapping, "filename": file.filename, "error": None})

# --- Accounting ledger screens: internal test slice; not production accounting software ---
from datetime import date as _date
from decimal import Decimal, InvalidOperation
from sqlalchemy import func
from app.models import ChartAccount, JournalEntryRecord, JournalLineRecord
from app.accounting_core import Account as CoreAccount, AccountType as CoreAccountType, FiscalPeriod, JournalEntry as CoreJournalEntry, JournalLine as CoreJournalLine, EntryStatus as CoreEntryStatus, validate_journal_entry, require_currency

def _ledger_client(db: Session, client_id: int, office_id: int) -> Client:
    client = client_for_office(db, client_id, office_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return client

def _ledger_accounts(db: Session, client_id: int):
    return db.scalars(select(ChartAccount).where(ChartAccount.client_id == client_id).order_by(ChartAccount.code)).all()

@app.get("/clients/{client_id}/accounts", response_class=HTMLResponse)
def chart_of_accounts_page(request: Request, client_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    return render(request, "chart_accounts.html", {"request": request, "user": user, "client": client, "accounts": _ledger_accounts(db, client.id), "error": None})

@app.post("/clients/{client_id}/accounts", response_class=HTMLResponse)
def create_chart_account(request: Request, client_id: int, code: Annotated[str, Form()], name: Annotated[str, Form()], account_type: Annotated[str, Form()], parent_id: Annotated[str, Form()] = "", is_postable: Annotated[str, Form()] = "yes", is_control_account: Annotated[str, Form()] = "no", csrf_token: Annotated[str, Form()] = "", db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    allowed = {"asset", "liability", "equity", "revenue", "expense"}
    code, name = code.strip(), name.strip()
    accounts = _ledger_accounts(db, client.id)
    if not code or not name or account_type not in allowed:
        return render(request, "chart_accounts.html", {"request": request, "user": user, "client": client, "accounts": accounts, "error": "أدخل كودًا واسمًا ونوع حساب صحيحًا / Enter a valid code, name, and account type"}, status_code=422)
    parent = None
    if parent_id.strip():
        try:
            parent = db.scalar(select(ChartAccount).where(ChartAccount.id == int(parent_id), ChartAccount.client_id == client.id))
        except ValueError:
            parent = None
        if parent is None:
            return render(request, "chart_accounts.html", {"request": request, "user": user, "client": client, "accounts": accounts, "error": "الحساب الأب غير صحيح / Invalid parent account"}, status_code=422)
    db.add(ChartAccount(client_id=client.id, office_id=user.office_id, code=code, name=name, account_type=account_type, parent_id=parent.id if parent else None, is_postable=(is_postable == "yes"), is_control_account=(is_control_account == "yes")))
    try:
        db.commit()
    except Exception:
        db.rollback()
        return render(request, "chart_accounts.html", {"request": request, "user": user, "client": client, "accounts": _ledger_accounts(db, client.id), "error": "الكود مستخدم بالفعل أو البيانات غير متوافقة / Code already exists or data is invalid"}, status_code=422)
    return RedirectResponse(f"/clients/{client.id}/accounts", status_code=303)

@app.get("/clients/{client_id}/journals", response_class=HTMLResponse)
def journal_list_page(request: Request, client_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    entries = db.scalars(select(JournalEntryRecord).where(JournalEntryRecord.client_id == client.id).order_by(JournalEntryRecord.entry_date.desc(), JournalEntryRecord.id.desc())).all()
    return render(request, "journals.html", {"request": request, "user": user, "client": client, "entries": entries})

@app.get("/clients/{client_id}/journals/new", response_class=HTMLResponse)
def new_journal_page(request: Request, client_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    accounts = [a for a in _ledger_accounts(db, client.id) if a.is_active and a.is_postable and not a.is_control_account]
    return render(request, "journal_new.html", {"request": request, "user": user, "client": client, "accounts": accounts, "today": _date.today().isoformat(), "error": None})

@app.post("/clients/{client_id}/journals/new", response_class=HTMLResponse)
def create_journal(request: Request, client_id: int, entry_date: Annotated[str, Form()], description: Annotated[str, Form()], account_id: Annotated[list[str], Form()], debit_amount: Annotated[list[str], Form()], credit_amount: Annotated[list[str], Form()], line_description: Annotated[list[str], Form()], csrf_token: Annotated[str, Form()], db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    accounts = [a for a in _ledger_accounts(db, client.id) if a.is_active and a.is_postable and not a.is_control_account]
    try:
        parsed_date = _date.fromisoformat(entry_date)
        if not (len(account_id) == len(debit_amount) == len(credit_amount) == len(line_description)) or len(account_id) < 2:
            raise ValueError("أدخل سطرين متطابقين على الأقل / Enter at least two complete lines")
        lines = []
        for idx, raw_id in enumerate(account_id):
            if not raw_id and not debit_amount[idx].strip() and not credit_amount[idx].strip():
                continue
            if not raw_id:
                raise ValueError("اختر حسابًا لكل سطر مستخدم / Choose an account for every used line")
            lines.append(CoreJournalLine(account_id=raw_id, debit=Decimal(debit_amount[idx] or "0"), credit=Decimal(credit_amount[idx] or "0"), description=line_description[idx]))
        if len(lines) < 2:
            raise ValueError("القيد يحتاج إلى سطرين على الأقل / At least two lines are required")
        account_map = {str(a.id): CoreAccount(id=str(a.id), code=a.code, name=a.name, account_type=CoreAccountType(a.account_type), active=a.is_active, postable=a.is_postable, control_account=a.is_control_account) for a in accounts}
        validated = validate_journal_entry(CoreJournalEntry(id="NEW", company_id=str(client.id), entry_date=parsed_date, currency=require_currency(client.currency), lines=tuple(lines), status=CoreEntryStatus.DRAFT), account_map, FiscalPeriod(_date(parsed_date.year, 1, 1), _date(parsed_date.year, 12, 31), True))
        next_number = (db.scalar(select(func.count(JournalEntryRecord.id)).where(JournalEntryRecord.client_id == client.id)) or 0) + 1
        record = JournalEntryRecord(client_id=client.id, office_id=user.office_id, entry_number=f"JE-{next_number:06d}", entry_date=parsed_date, currency=validated.currency, description=description.strip() or "قيد يدوي / Manual journal", status="draft", created_by_user_id=user.id)
        db.add(record)
        db.flush()
        for line in lines:
            debit, credit = line.normalized_amounts()
            db.add(JournalLineRecord(journal_entry_id=record.id, client_id=client.id, account_id=int(line.account_id), debit_amount=debit, credit_amount=credit, description=line.description.strip()))
        db.commit()
        return RedirectResponse(f"/clients/{client.id}/journals/{record.id}", status_code=303)
    except (ValueError, InvalidOperation, KeyError) as exc:
        db.rollback()
        return render(request, "journal_new.html", {"request": request, "user": user, "client": client, "accounts": accounts, "today": entry_date or _date.today().isoformat(), "error": str(exc)}, status_code=422)

@app.get("/clients/{client_id}/journals/{entry_id}", response_class=HTMLResponse)
def journal_detail_page(request: Request, client_id: int, entry_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    entry = db.scalar(select(JournalEntryRecord).where(JournalEntryRecord.id == entry_id, JournalEntryRecord.client_id == client.id, JournalEntryRecord.office_id == user.office_id))
    if entry is None:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    lines = db.scalars(select(JournalLineRecord).where(JournalLineRecord.journal_entry_id == entry.id, JournalLineRecord.client_id == client.id)).all()
    account_ids = {line.account_id for line in lines}
    accounts = {a.id: a for a in db.scalars(select(ChartAccount).where(ChartAccount.client_id == client.id, ChartAccount.id.in_(account_ids))).all()} if account_ids else {}
    total_debit = sum((line.debit_amount for line in lines), Decimal("0.00"))
    total_credit = sum((line.credit_amount for line in lines), Decimal("0.00"))
    return render(request, "journal_detail.html", {"request": request, "user": user, "client": client, "entry": entry, "lines": lines, "accounts": accounts, "total_debit": total_debit, "total_credit": total_credit})

@app.post("/clients/{client_id}/journals/{entry_id}/transition")
def transition_journal(request: Request, client_id: int, entry_id: int, action: Annotated[str, Form()], csrf_token: Annotated[str, Form()], db: Session = Depends(get_db)):
    check_csrf(request, csrf_token)
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    entry = db.scalar(select(JournalEntryRecord).where(JournalEntryRecord.id == entry_id, JournalEntryRecord.client_id == client.id, JournalEntryRecord.office_id == user.office_id))
    if entry is None:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    allowed = {"submit": ("draft", "submitted"), "approve": ("submitted", "approved"), "post": ("approved", "posted")}
    if action not in allowed or entry.status != allowed[action][0]:
        raise HTTPException(status_code=409, detail="Invalid journal status transition.")
    # Minimum maker-checker safeguard for this MVP: the journal creator cannot
    # approve or post their own entry. Role-based permissions and durable
    # approver/poster identity fields are still required before production.
    if action in {"approve", "post"} and entry.created_by_user_id == user.id:
        raise HTTPException(status_code=403, detail="Segregation of duties: the journal creator cannot approve or post their own entry.")
    lines = db.scalars(select(JournalLineRecord).where(JournalLineRecord.journal_entry_id == entry.id, JournalLineRecord.client_id == client.id)).all()
    account_rows = db.scalars(select(ChartAccount).where(ChartAccount.client_id == client.id)).all()
    account_map = {str(a.id): CoreAccount(id=str(a.id), code=a.code, name=a.name, account_type=CoreAccountType(a.account_type), active=a.is_active, postable=a.is_postable, control_account=a.is_control_account) for a in account_rows}
    try:
        if action == "submit":
            core_entry = CoreJournalEntry(id=str(entry.id), company_id=str(client.id), entry_date=entry.entry_date, currency=entry.currency, lines=tuple(CoreJournalLine(account_id=str(line.account_id), debit=line.debit_amount, credit=line.credit_amount, description=line.description) for line in lines), status=CoreEntryStatus.DRAFT)
            validate_journal_entry(core_entry, account_map, FiscalPeriod(_date(entry.entry_date.year, 1, 1), _date(entry.entry_date.year, 12, 31), True))
        entry.status = allowed[action][1]
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=f"Journal validation failed: {exc}")
    return RedirectResponse(f"/clients/{client.id}/journals/{entry.id}", status_code=303)

@app.get("/clients/{client_id}/trial-balance", response_class=HTMLResponse)
def trial_balance_page(request: Request, client_id: int, db: Session = Depends(get_db)):
    user = require_user(request, db)
    client = _ledger_client(db, client_id, user.office_id)
    rows = []
    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")
    posted_ids = select(JournalEntryRecord.id).where(JournalEntryRecord.client_id == client.id, JournalEntryRecord.status == "posted")
    for account in _ledger_accounts(db, client.id):
        debit = db.scalar(select(func.coalesce(func.sum(JournalLineRecord.debit_amount), 0)).where(JournalLineRecord.client_id == client.id, JournalLineRecord.account_id == account.id, JournalLineRecord.journal_entry_id.in_(posted_ids))) or Decimal("0.00")
        credit = db.scalar(select(func.coalesce(func.sum(JournalLineRecord.credit_amount), 0)).where(JournalLineRecord.client_id == client.id, JournalLineRecord.account_id == account.id, JournalLineRecord.journal_entry_id.in_(posted_ids))) or Decimal("0.00")
        if debit or credit:
            rows.append({"account": account, "debit": debit, "credit": credit, "balance": debit-credit})
            total_debit += debit
            total_credit += credit
    return render(request, "trial_balance.html", {"request": request, "user": user, "client": client, "rows": rows, "total_debit": total_debit, "total_credit": total_credit})
