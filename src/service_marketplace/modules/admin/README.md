# admin

- Responsibility: admin-facing orchestration and moderation.
- Owned entities in Phase 2: `system_settings`
- Deferred beyond Phase 2: `admin_actions`
- Allowed dependencies: `identity`, `catalog`, `masters`, `orders`, `dispatch`, `reviews`, `penalties`, `reliability`, `audit`, `notifications`
- Forbidden dependencies: direct persistence imports from other modules
- Planned subdirectories: `application/`, `transport/`, `queries/`, `persistence/`
- Phase 7 status: admin orchestration and read/query tooling only; no direct persistence mutation, transport, or UI yet
