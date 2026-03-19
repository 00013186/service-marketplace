# penalties

- Responsibility: penalty rule resolution, penalty event application, and waivers.
- Owned entities in Phase 2: `penalty_rules`, `penalty_events`
- Allowed dependencies: `orders`, `dispatch`, `reliability`, `notifications`, `audit`
- Forbidden dependencies: direct mutation of `orders`, `order_assignments`, or `master_profiles`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 4 status: service foundation only, no scanners, jobs, transport, or admin tooling yet