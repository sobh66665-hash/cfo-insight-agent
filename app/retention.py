from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


DEFAULT_EXPORT_GRACE_DAYS = 30
DEFAULT_DELETE_AFTER_DAYS = 90
DEFAULT_BACKUP_RETENTION_DAYS = 35


@dataclass(frozen=True)
class RetentionDeadlines:
    export_until: datetime
    delete_by: datetime


def retention_deadlines(
    subscription_ended_at: datetime,
    *,
    export_grace_days: int = DEFAULT_EXPORT_GRACE_DAYS,
    delete_after_days: int = DEFAULT_DELETE_AFTER_DAYS,
) -> RetentionDeadlines:
    """Calculate subscription-related deadlines; this function does not delete data."""
    if export_grace_days < 0 or delete_after_days < 0:
        raise ValueError("Retention periods cannot be negative.")
    ended = subscription_ended_at
    if ended.tzinfo is None:
        ended = ended.replace(tzinfo=timezone.utc)
    return RetentionDeadlines(
        export_until=ended + timedelta(days=export_grace_days),
        delete_by=ended + timedelta(days=delete_after_days),
    )


def backup_expiry(created_at: datetime, *, retention_days: int = DEFAULT_BACKUP_RETENTION_DAYS) -> datetime:
    """Return the expiry for one backup measured from its creation time."""
    if retention_days < 0:
        raise ValueError("Backup retention cannot be negative.")
    created = created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return created + timedelta(days=retention_days)
