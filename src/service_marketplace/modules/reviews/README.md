# reviews

- Responsibility: review container, append-only history, moderation visibility, and public rating aggregation.
- Owned entities in Phase 2: `reviews`, `review_history`
- Allowed dependencies: `orders`, `masters`, `audit`, `notifications`
- Forbidden dependencies: direct mutation of `master_profiles`
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 7 status: executable review persistence plus moderation workflow and public-rating rebuild; no transport or admin UI yet
