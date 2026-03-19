# dispatch

- Responsibility: ranked batch dispatch, offer lifecycle, acceptance orchestration, and assignment lifecycle.
- Owned entities in Phase 4.5: `order_offers`, `order_assignments`
- Deferred beyond Phase 4.5: `order_dispatch_batches`
- Allowed dependencies: `orders`, `masters`, `notifications`, `audit`
- Forbidden dependencies: direct mutation of `orders` or `master_profiles`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `jobs/`, `queries/`
- Phase 4.5 status: domain/application/public foundation plus concrete persistence adapters for executable service construction; no transport or jobs yet