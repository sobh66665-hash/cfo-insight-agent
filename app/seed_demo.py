from __future__ import annotations
import os
from sqlalchemy import select
from app.db import Base, SessionLocal, engine
from app import models  # noqa: F401
from app.models import Client, Office, User
from app.security import hash_password
def main() -> None:
    password = os.getenv("DEMO_PASSWORD", "")
    if len(password) < 12:
        raise SystemExit("Set DEMO_PASSWORD to a unique value of at least 12 characters; no default password is provided.")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "demo@example.test"))
        if user:
            print("Synthetic demo user already exists; no changes made.")
            return
        office = Office(name="Synthetic Demo Accounting Office")
        db.add(office)
        db.flush()
        user = User(office_id=office.id, email="demo@example.test", password_hash=hash_password(password), role="office_admin")
        db.add(user)
        db.add(Client(office_id=office.id, name="Example Retail Co. (Synthetic)", business_activity="Retail", country=None, currency=None, fiscal_year_start_month=None, owner_goal="Improve gross margin; synthetic training data only."))
        db.commit()
        print("Created synthetic demo account: demo@example.test. Password was read from DEMO_PASSWORD.")
if __name__ == "__main__":
    main()
