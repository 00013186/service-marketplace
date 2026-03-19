# Phase 1 File Plan

## Scope
Phase 1 creates:
- repository control files
- documentation files
- package roots
- framework bootstrap ownership files
- module root packages

Phase 1 does not create:
- DB models
- repositories
- migrations
- Telegram handlers
- Celery tasks
- tests
- feature `public.py`
- feature subpackages

## Required Root Files
- `AGENTS.md`
- `README.md`
- `pyproject.toml`
- `.env.example`
- `.gitignore`
- `.editorconfig`

## Required Docs
- `docs/README.md`
- `docs/architecture.md`
- `docs/repository_structure.md`
- `docs/module_boundaries.md`
- `docs/data_flow.md`
- `docs/coding_rules_for_agents.md`
- `docs/delivery_phases.md`
- `docs/phase1_file_plan.md`
- `docs/creation_order.md`
- `docs/phase1_acceptance_checklist.md`
- `docs/phase1_risks.md`

## Required Source Bootstrap Files
- `src/service_marketplace/__init__.py`
- `src/service_marketplace/app/__init__.py`
- `src/service_marketplace/app/config.py`
- `src/service_marketplace/app/logging.py`
- `src/service_marketplace/app/http.py`
- `src/service_marketplace/common/__init__.py`
- `src/service_marketplace/db/__init__.py`
- `src/service_marketplace/jobs/__init__.py`
- `src/service_marketplace/jobs/celery_app.py`
- `src/service_marketplace/modules/__init__.py`

## Required Module Root Files
For each locked MVP module:
- `README.md`
- `__init__.py`

Modules:
- `audit`
- `identity`
- `catalog`
- `masters`
- `orders`
- `dispatch`
- `fulfillment`
- `reviews`
- `penalties`
- `reliability`
- `notifications`
- `admin`
- `telegram_gateway`
