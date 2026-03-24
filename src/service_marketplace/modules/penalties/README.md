# penalties

- Responsibility: penalty rule resolution, assignment inactivity deadline policy, inactivity scanning/execution, penalty event application, and waivers.
- Owned entities in Phase 6: `penalty_rules`, `penalty_events`
- Allowed dependencies: `orders`, `dispatch`, `reliability`, `notifications`, `audit`
- Forbidden dependencies: direct mutation of `orders`, `order_assignments`, or `master_profiles`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 7 status: executable penalty services plus admin waiver support; no admin transport or UI yet
