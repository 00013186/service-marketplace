# reviews

- Responsibility: review container, append-only history, moderation visibility, and public rating aggregation.
- Owned entities in Phase 2: `reviews`, `review_history`
- Allowed dependencies: `orders`, `masters`, `audit`, `notifications`
- Forbidden dependencies: direct mutation of `master_profiles`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 4 status: service foundation only, no transport, jobs, or admin moderation workflow yet