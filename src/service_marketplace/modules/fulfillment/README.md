# fulfillment

- Responsibility: meaningful tracked master actions and post-assignment progress workflow.
- Owned entities in Phase 4.5: none
- Deferred beyond Phase 4.5: `master_activity_events`
- Allowed dependencies: `orders`, `dispatch`, `notifications`, `audit`
- Forbidden dependencies: direct writes to `orders` or `order_assignments`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 4.5 status: domain/application/public foundation and wiring-ready service construction through orders, dispatch, audit, and outbound adapters; no transport, jobs, or persistence tables yet