# audit

- Responsibility: append-only business audit trail.
- Owned entities in Phase 4.5: `audit_events`
- Allowed dependencies: `db`, `common`
- Forbidden dependencies: business-module persistence, application orchestration, or transport code
- Planned subdirectories beyond Phase 4.5: `application/`, `queries/`
- Phase 7 status: append-only audit writer plus read-only timeline query surface; no audit transport or orchestration layer
