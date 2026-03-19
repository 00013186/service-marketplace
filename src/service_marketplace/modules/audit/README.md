# audit

- Responsibility: append-only business audit trail.
- Owned entities in Phase 4.5: `audit_events`
- Allowed dependencies: `db`, `common`
- Forbidden dependencies: business-module persistence, application orchestration, or transport code
- Planned subdirectories beyond Phase 4.5: `application/`, `queries/`
- Phase 4.5 status: minimal persistence slice only (`persistence/models.py`, `persistence/event_store.py`); no audit services, queries, or transport yet