from __future__ import annotations

from alembic import context
from sqlalchemy import create_engine, pool

from app.config import DATABASE_URL
from app.db import Base
from app import models  # noqa: F401 - register model metadata

config = context.config
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    raise RuntimeError(
        "This bootstrap migration uses metadata-driven table creation and requires an online database connection."
    )


def run_migrations_online() -> None:
    connectable = create_engine(DATABASE_URL, poolclass=pool.NullPool, future=True)
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
