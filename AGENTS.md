# AGENTS.md

## Phase Status
- Current status: Phase 8 hardening and verification only.
- Allowed in Phase 8: test foundation, contract and boundary verification, worker idempotency checks, Telegram transport-thin verification, admin auditability verification, minimal smoke checks, and developer run/check alignment.
- Not allowed in Phase 8: new product features, admin UI or transport, new Telegram flows, new business workflows, new migrations, or new persistence-model changes.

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
11. The approved Phase 4.6 deadline-source bridge contract.
12. The approved Phase 5 contract for Telegram transport integration.
13. The approved Phase 6 contract for background execution.
14. The approved Phase 7 contract for admin and operational tooling.
15. The approved Phase 8 contract for test foundation, hardening, and verification.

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

## Phase 8 Stop Rule
Stop when Phase 8 hardening is complete. Do not add:
- new product or admin transport features
- new Telegram handler flows
- new business workflows
- new migrations or persistence-model changes
- speculative post-MVP expansion work
