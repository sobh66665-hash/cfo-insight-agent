# Database migrations

Run migrations against a configured database:

```bash
alembic upgrade head
```

The first revision is an additive bootstrap for the internal-review MVP. It creates
missing tables from the application metadata and leaves existing legacy tables
intact. It is intentionally not a production migration strategy: future revisions
must use frozen explicit Alembic operations, be tested against a copy of existing
data, and include a reviewed rollback/recovery plan.

Do not run migrations against a production database until the multi-workspace
authorization paths, data-retention worker, backup expiry procedure, and migration
restore procedure have passed a separate security review. SQLite `create_all`
does not retrofit constraints onto existing tables; the new constraints apply to
new tables created by this revision.
