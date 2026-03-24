# dispatch

- Responsibility: ranked batch dispatch, offer lifecycle, acceptance orchestration, assignment lifecycle, and service-owned offer expiry execution.
- Owned entities in Phase 6: `order_offers`, `order_assignments`
- Deferred beyond Phase 6: `order_dispatch_batches`
- Allowed dependencies: `orders`, `masters`, `notifications`, `audit`
- Forbidden dependencies: direct mutation of `orders` or `master_profiles`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `jobs/`, `queries/`
- Phase 6 status: executable dispatch service with penalties-backed assignment deadlines and service-owned offer expiry orchestration; no admin tooling yet
