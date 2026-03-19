# Module Boundaries

## Global Rules
- Each module owns its tables and writes.
- Cross-module imports may target only another module's future `public.py`.
- No module may import another module's future ORM models or repositories.
- `admin` orchestrates other modules and does not bypass their write rules.

## telegram_gateway
- Responsibility: Telegram webhook and callback transport only.
- Owned entities: `processed_telegram_updates`
- Allowed dependencies: `identity`, `orders`, `dispatch`, `fulfillment`, `reviews`, `admin`, `notifications`, `audit`
- Forbidden dependencies: other modules' future `persistence`

## identity
- Responsibility: actor identity, Telegram account binding, client profile resolution.
- Owned entities: `users`, `telegram_accounts`, `client_profiles`
- Allowed dependencies: `audit`
- Forbidden dependencies: feature persistence outside the module

## catalog
- Responsibility: one-city service area and category catalog.
- Owned entities: `service_categories`, `service_areas`
- Allowed dependencies: `audit`
- Forbidden dependencies: feature persistence outside the module

## masters
- Responsibility: master profile, lifecycle, availability, exact eligibility, denormalized public rating, and internal reliability read model.
- Owned entities: `master_profiles`, `master_categories`, `master_service_areas`
- Allowed dependencies: `catalog`, `audit`
- Forbidden dependencies: feature persistence outside this module

## orders
- Responsibility: order aggregate and canonical order status transitions.
- Owned entities: `orders`, `order_events`
- Allowed dependencies: `identity`, `catalog`, `audit`
- Forbidden dependencies: direct mutation of other modules' tables

## dispatch
- Responsibility: ranked batch dispatch, offer lifecycle, acceptance transaction, and assignment lifecycle.
- Owned entities: `order_offers`, `order_assignments`
- Allowed dependencies: `orders`, `masters`, `notifications`, `audit`
- Forbidden dependencies: direct mutation of `orders` or `master_profiles`
- Deferred beyond Phase 2: `order_dispatch_batches`

## fulfillment
- Responsibility: meaningful tracked master actions and progress workflow.
- Owned entities: none in Phase 2
- Allowed dependencies: `orders`, `dispatch`, `notifications`, `audit`
- Forbidden dependencies: direct writes to `orders` or `order_assignments`
- Deferred beyond Phase 2: `master_activity_events`

## reviews
- Responsibility: review container, append-only history, and moderation visibility.
- Owned entities: `reviews`, `review_history`
- Allowed dependencies: `orders`, `masters`, `audit`, `notifications`
- Forbidden dependencies: direct mutation of `master_profiles`

## penalties
- Responsibility: penalty rules, penalty application, and waivers.
- Owned entities: `penalty_rules`, `penalty_events`
- Allowed dependencies: `orders`, `dispatch`, `reliability`, `notifications`, `audit`
- Forbidden dependencies: direct mutation of `orders`, `order_assignments`, or `master_profiles`

## reliability
- Responsibility: internal reliability ledger and snapshots.
- Owned entities: `reliability_score_ledger`, `reliability_snapshots`
- Allowed dependencies: `masters`, `audit`
- Forbidden dependencies: feature persistence outside the module

## notifications
- Responsibility: durable outbound notifications.
- Owned entities: `outbound_events`
- Allowed dependencies: `audit`
- Forbidden dependencies: feature persistence outside the module
- Deferred beyond Phase 2: `notification_deliveries`

## admin
- Responsibility: admin-facing orchestration and moderation.
- Owned entities: `system_settings`
- Allowed dependencies: `identity`, `catalog`, `masters`, `orders`, `dispatch`, `reviews`, `penalties`, `reliability`, `audit`, `notifications`
- Forbidden dependencies: direct persistence imports from other modules
- Deferred beyond Phase 2: `admin_actions`

## audit
- Responsibility: append-only business audit trail.
- Owned entities: none in Phase 2
- Allowed dependencies: `db`, `common`
- Forbidden dependencies: business modules
- Deferred beyond Phase 2: `audit_events`
