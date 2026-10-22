import os
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SESSION_SECRET", "test-only-secret-not-for-deployment")
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.db import Base, get_db
from app.main import app
from app.models import Client, Office, User
from app.security import hash_password
@pytest.fixture()
def test_context():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with TestingSession() as db:
        office_a, office_b = Office(name="Office A"), Office(name="Office B")
        db.add_all([office_a, office_b])
        db.flush()
        user_a = User(office_id=office_a.id, email="a@example.test", password_hash=hash_password("correct-horse-battery"), role="office_admin")
        user_b = User(office_id=office_b.id, email="b@example.test", password_hash=hash_password("another-correct-password"), role="office_admin")
        client_a, client_b = Client(office_id=office_a.id, name="Client A", currency="USD"), Client(office_id=office_b.id, name="Client B", currency="SAR")
        db.add_all([user_a, user_b, client_a, client_b])
        db.commit()
        ids = {"user_a": user_a.id, "user_b": user_b.id, "client_a": client_a.id, "client_b": client_b.id}
    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, ids
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
