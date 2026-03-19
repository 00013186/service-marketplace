# masters

- Responsibility: master profile, lifecycle, availability, exact eligibility, and denormalized public rating and reliability.
- Owned entities in Phase 2: `master_profiles`, `master_categories`, `master_service_areas`
- Deferred beyond Phase 2: `master_status_history`
- Allowed dependencies: `catalog`, `audit`
- Forbidden dependencies: feature persistence outside this module
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 2 status: persistence foundation only, no services yet
