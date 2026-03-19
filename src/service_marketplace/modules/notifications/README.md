# notifications

- Responsibility: durable outbound notifications.
- Owned entities in Phase 4.5: `outbound_events`
- Deferred beyond Phase 4.5: `notification_deliveries`
- Allowed dependencies: `audit`, `db`, `common`
- Forbidden dependencies: feature persistence outside this module or delivery transport logic
- Planned subdirectories beyond Phase 4.5: `application/`, `domain/`, `jobs/`, `queries/`
- Phase 4.5 status: persistence adapter bridge only; outbound DTO alignment adds `aggregate_type`, `channel`, and `recipient_ref` so valid `outbound_events` rows can be written