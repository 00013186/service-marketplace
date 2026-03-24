# reliability

- Responsibility: internal reliability ledger, score rebuild, snapshots, and master reliability projection.
- Owned entities in Phase 6: `reliability_score_ledger`, `reliability_snapshots`
- Allowed dependencies: `masters`, `audit`, `admin`
- Forbidden dependencies: feature persistence writes outside this module
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 6 status: executable reliability service with persistence adapters; no transport, jobs of its own, or admin adjustment workflow yet
