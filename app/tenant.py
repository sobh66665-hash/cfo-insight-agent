from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Client, User
def client_for_office(db: Session, client_id: int, office_id: int) -> Client | None:
    """Resolve a client only inside the caller's office boundary."""
    return db.scalar(select(Client).where(Client.id == client_id, Client.office_id == office_id))
def user_by_session(db: Session, user_id: int | None) -> User | None:
    if user_id is None:
        return None
    return db.scalar(select(User).where(User.id == user_id))
