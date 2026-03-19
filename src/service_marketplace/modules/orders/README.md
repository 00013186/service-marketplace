# orders

- Responsibility: order aggregate, canonical order status transitions, and order lifecycle orchestration.
- Owned entities in Phase 4.5: `orders`, `order_events`
- Allowed dependencies: `identity`, `catalog`, `audit`
- Forbidden dependencies: direct mutation of other modules' tables
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 4.5 status: domain/application/public foundation plus concrete persistence adapters for executable service construction; no transport or jobs yet