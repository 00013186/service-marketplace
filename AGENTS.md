# AGENTS.md

## Phase Status
- Current status: Phase 4.5 adapter/composition bridge only.
- Allowed in Phase 4.5: minimal outbound DTO contract correction (`aggregate_type`, `channel`, `recipient_ref`), SQLAlchemy unit-of-work adapter/factory, minimal `audit_events` schema correction, concrete audit/outbound persistence adapters, concrete orders/dispatch persistence adapters, and centralized service construction in `app/wiring.py`.
- Not allowed in Phase 4.5: Telegram handlers, webhook routing, polling, Celery tasks, scheduled scanners, notification delivery workers, admin tools, tests, or Phase 5+ transport work.

## Source Of Truth
Read and follow these documents in this order:
1. `docs/architecture.md`
2. `docs/repository_structure.md`
3. `docs/module_boundaries.md`
4. `docs/data_flow.md`
5. `docs/coding_rules_for_agents.md`
6. `docs/delivery_phases.md`
7. The approved Phase 2 contract and naming alignment for this repository.
8. The approved Phase 3 contract for orders, dispatch, and fulfillment service foundations.
9. The approved Phase 4 contract for reviews, reliability, and penalties service foundations.
10. The approved Phase 4.5 adapter/composition bridge contract, including the minimal outbound DTO correction.

## Non-Negotiable Rules
- Keep the project as a modular monolith.
- PostgreSQL is the source of truth for orders, assignments, reviews, penalties, reliability, and audit history.
- Redis is not a source of truth.
- No business logic in Telegram handlers.
- No direct DB writes from handlers.
- No cross-module table mutation without service orchestration.
- All critical actions must write audit events once implementation begins.
- All status transitions must go through the owning application/domain services.

## Module Boundary Rules
- Each business module owns its own tables and write logic.
- Cross-module imports may target only another module's future or current `public.py`.
- Do not import another module's `persistence`, `domain`, `transport`, or ORM models.
- `admin` orchestrates other modules and does not bypass their write rules.

## Phase 4.5 Stop Rule
Stop before Phase 5 begins. Do not add:
- Telegram webhook or callback handlers
- Telegram transport files
- `app/http.py` Telegram wiring
- polling mode
- Celery tasks or schedules
- scheduled inactivity scanners
- notification delivery logic
- admin tools or admin UI
- tests
- new migrations or persistence-model changes except the approved `audit_events` correction