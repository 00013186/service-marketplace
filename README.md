# Service Marketplace Backend

Telegram-based service marketplace backend for a locked MVP built as a modular monolith.

## Current Status
- Phase 4.5 only: adapter/composition bridge for executable orders, dispatch, and fulfillment services.
- Minimal contract alignment in this phase: outbound event DTOs now include `aggregate_type`, `channel`, and `recipient_ref` so valid `outbound_events` rows can be persisted.
- No Telegram handlers, webhook routing, Celery tasks, scheduled inactivity scanners, admin tools, notification delivery logic, or tests exist yet.

## Stack
- Python
- FastAPI
- PostgreSQL
- Redis
- Celery
- SQLAlchemy
- Alembic
- Telegram Bot API

## Read First
- `docs/README.md`
- `AGENTS.md`

## Package Layout
- `src/service_marketplace/app/`: framework bootstrap ownership
- `src/service_marketplace/common/`: shared primitives namespace
- `src/service_marketplace/db/`: DB infrastructure namespace
- `src/service_marketplace/jobs/`: global background runtime namespace
- `src/service_marketplace/modules/`: business module roots

## MVP Boundaries
- One city
- District-based matching through `service_areas`
- Ranked batch dispatch, top 10 per batch
- One active order per master
- Configurable 1-hour inactivity penalty
- One review per completed order with 24-hour edit window