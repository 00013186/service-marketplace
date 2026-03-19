# admin

- Responsibility: admin-facing orchestration and moderation.
- Owned entities in Phase 2: `system_settings`
- Deferred beyond Phase 2: `admin_actions`
- Allowed dependencies: `identity`, `catalog`, `masters`, `orders`, `dispatch`, `reviews`, `penalties`, `reliability`, `audit`, `notifications`
- Forbidden dependencies: direct persistence imports from other modules
- Planned subdirectories: `application/`, `transport/`, `queries/`, `persistence/`
- Phase 2 status: persistence foundation only, no services yet
