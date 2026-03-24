# Delivery Phases

## Phase 1
- Repository bootstrap only
- Docs, package roots, bootstrap ownership files, module roots

## Phase 2
- Database models and migrations

## Phase 3
- Core services for orders and dispatch

## Phase 4
- Reviews, penalties, and reliability service foundation

## Phase 4.5
- Adapter/composition bridge before Telegram transport
- Minimal outbound DTO contract correction: `aggregate_type`, `channel`, `recipient_ref`
- Minimal audit schema correction: `audit_events`
- Concrete persistence adapters and centralized service wiring

## Phase 4.6
- Deadline-source bridge before Telegram transport
- Minimal dispatch contract correction for `next_master_action_due_at`
- Penalties-backed assignment deadline provider
- Centralized wiring update for executable dispatch acceptance

## Phase 5
- Telegram integration

## Phase 6
- Background jobs
- Outbox execution, inactivity scanning, offer expiry execution, and worker/bootstrap wiring only

## Phase 7
- Admin tools
- Owner-module admin writes, audit/history queries, and admin orchestration only
- No admin transport or UI yet

## Phase 8
- Tests and hardening
- Contract, boundary, idempotency, and smoke verification only
- No new feature or schema work

Each phase must finish with explicit review gates before the next one begins.
