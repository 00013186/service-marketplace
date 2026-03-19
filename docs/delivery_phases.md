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

## Phase 5
- Telegram integration

## Phase 6
- Background jobs

## Phase 7
- Admin tools

## Phase 8
- Tests and hardening

Each phase must finish with explicit review gates before the next one begins.