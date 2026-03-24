# Local Verification

## Scope
Phase 8 verification covers the already-built MVP only.
Do not use these commands to add new product features or schema changes.

## Prerequisites
- Install dev dependencies: `pip install -e .[dev]`
- Provide runtime env vars needed by the app when running smoke or integration subsets.
- Integration tests require a reachable PostgreSQL database that already matches the approved schema.

## Recommended Order
1. `ruff check src tests`
2. `pytest tests/architecture tests/unit`
3. `pytest -m smoke`
4. `pytest -m integration`

## Notes
- Architecture tests verify module boundaries and thin entrypoints.
- Unit tests verify owner-module behavior with fakes.
- Smoke tests verify app, worker, admin, and transport entrypoint construction.
- Integration tests are allowed to skip when local DB prerequisites are not configured.
