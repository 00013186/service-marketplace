# orders

- Responsibility: order aggregate, canonical order status transitions, and order lifecycle orchestration.
- Owned entities in Phase 4.5: `orders`, `order_events`
- Allowed dependencies: `identity`, `catalog`, `audit`
- Forbidden dependencies: direct mutation of other modules' tables
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 7 status: executable lifecycle service plus explicit admin override entrypoints for force-cancel and force-reopen; no admin transport or UI yet
