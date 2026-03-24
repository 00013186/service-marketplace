# masters

- Responsibility: master profile, lifecycle, availability, exact eligibility, and denormalized public rating and reliability.
- Owned entities in Phase 2: `master_profiles`, `master_categories`, `master_service_areas`
- Deferred beyond Phase 2: `master_status_history`
- Allowed dependencies: `catalog`, `audit`
- Forbidden dependencies: feature persistence outside this module
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 7 status: executable lifecycle service and public contract for admin-driven approve/reject/suspend/reactivate actions; no transport yet
