# Locked MVP Architecture Spec

## System Goals
- Build a Telegram-first service marketplace backend for one city.
- Match masters by exact leaf category and exact district through persisted `service_areas`.
- Keep PostgreSQL as the source of truth.
- Keep Telegram handlers transport-thin.
- Prevent double assignment during concurrent acceptance.
- Use ranked batch dispatch instead of full broadcast.
- Enforce configurable inactivity penalties using persisted deadlines and background jobs.
- Keep public rating separate from internal reliability.

## Locked MVP Scope
- One city only.
- District-based matching only.
- Off-platform pricing and payment.
- Ranked dispatch in batches of 10.
- One active order per master globally.
- Meaningful inactivity reset actions:
  - `contacted_client`
  - `on_the_way`
  - `in_progress`
  - `waiting_client_confirmation`
- Inactivity breach outcome:
  - apply penalty
  - log penalty
  - revoke assignment
  - reopen order
  - dispatch next eligible batch
  - flag for admin visibility
- One client review per completed order.
- Review editable for 24 hours.
- Full append-only review history.

## User Roles
- Client
- Master
- Admin
- System

## Geography And Catalog
- MVP operates in one city.
- Exact district matching is persisted through `service_areas`.
- Each `service_area` represents a district within the supported city.
- Orders must reference one leaf category and one `service_area`.
- Masters must be eligible for exact leaf categories and exact `service_areas`.

## Order Statuses
- `draft`
- `submitted`
- `open_for_offers`
- `assigned`
- `in_progress`
- `waiting_client_confirmation`
- `completed`
- `canceled`
- `expired`

## Explicit Order Transitions
- `draft -> submitted`
- `submitted -> open_for_offers`
- `open_for_offers -> assigned`
- `open_for_offers -> expired`
- `assigned -> in_progress`
- `assigned -> waiting_client_confirmation`
- `assigned -> open_for_offers`
- `assigned -> canceled`
- `in_progress -> waiting_client_confirmation`
- `in_progress -> open_for_offers`
- `in_progress -> canceled`
- `waiting_client_confirmation -> completed`
- `waiting_client_confirmation -> in_progress`
- `waiting_client_confirmation -> canceled`

## Master States
Lifecycle:
- `pending_application`
- `pending_verification`
- `active`
- `paused_by_master`
- `temporarily_blocked`
- `suspended`
- `deactivated`

Availability:
- `available`
- `busy`
- `offline`

## Dispatch Workflow
Eligibility:
- exact leaf category
- exact `service_area`
- lifecycle `active`
- availability `available`
- zero active orders
- not previously offered the same order

Ranking:
- reliability score descending
- deterministic fairness tie-breaker

Flow:
1. Order is submitted and opened for offers.
2. System computes ranked eligible masters.
3. System creates batch 1 with up to 10 offers.
4. If no one accepts before timeout, create the next batch from remaining eligible masters.
5. Stop immediately when one master accepts.
6. Expire the order if no eligible masters remain.

## Inactivity Penalty Workflow
1. On assignment, persist `last_meaningful_master_action_at` and `next_master_action_due_at`.
2. Reset the deadline only on tracked meaningful actions.
3. A background job scans overdue `assigned` and `in_progress` orders.
4. Recheck state inside a DB transaction.
5. Apply the configured inactivity penalty.
6. Record penalty and reliability delta.
7. Revoke assignment.
8. Reopen the order.
9. Dispatch the next eligible batch.
10. Flag the case for admin visibility.

## Review And Rating Rules
- Exactly one review container per completed order.
- One client may submit and edit that review for 24 hours.
- Each change creates a new append-only history row.
- Only the latest approved review history row is public.
- Public rating uses approved reviews only.
- Reliability is internal and separate.

## Core Persistence Principles
- PostgreSQL is the source of truth for orders, assignments, reviews, penalties, reliability, and audit history.
- Redis is used only for broker, cache, rate limiting, or ephemeral dialog state.
- All important actions must be auditable.
- Race conditions on acceptance must be prevented by transactional DB logic.

## Deferred Beyond MVP
- Multi-city support
- Radius matching
- Quotes and bidding
- In-app payments
- Multi-capacity masters
- Rich category-specific forms
- Disputes module
- Advanced ranking models
