# Coding Rules For Agents

## Non-Negotiable Rules
- No business logic in Telegram handlers.
- No direct DB writes from handlers.
- No cross-module table mutation without service orchestration.
- PostgreSQL is the source of truth.
- Redis is not the source of truth.
- All critical actions must write audit events.
- All status transitions must go through owning application/domain services.
- Background jobs must be idempotent.
- Keep changes small and reviewable.

## Layer Rules
- `transport` may parse and map only.
- `application` owns orchestration and transaction boundaries.
- `domain` owns pure business rules.
- `persistence` owns ORM models and repositories only.
- `jobs` are thin wrappers around application services.

## Phase 1 Rules
- Do not create business subpackages yet.
- Do not create DB models or migrations.
- Do not create Telegram handlers.
- Do not create Celery tasks.
- Do not create tests yet.
