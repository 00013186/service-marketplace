# reliability

- Responsibility: internal reliability ledger, score rebuild, snapshots, and master reliability projection.
- Owned entities in Phase 2: `reliability_score_ledger`, `reliability_snapshots`
- Allowed dependencies: `masters`, `audit`
- Forbidden dependencies: feature persistence outside this module
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 4 status: service foundation only, no transport, jobs, or admin adjustment workflow yet