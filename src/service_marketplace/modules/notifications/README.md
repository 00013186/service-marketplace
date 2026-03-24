# notifications

- Responsibility: durable outbound notifications and outbox execution.
- Owned entities in Phase 6: `outbound_events`
- Deferred beyond Phase 6: `notification_deliveries`
- Allowed dependencies: `audit`, `db`, `common`, `identity`, `orders`, `dispatch`, `reviews`, `penalties`
- Forbidden dependencies: inbound Telegram handler logic, feature persistence writes outside this module
- Planned subdirectories beyond Phase 6: `application/`, `domain/`, `transport/`, `jobs/`, `queries/`
- Phase 6 status: outbox execution foundation only; no admin tooling or new inbound transport flows
