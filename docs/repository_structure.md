# Repository Structure

## Shape
Use one modular monolith repository with one deployable backend.

```text
/
├─ AGENTS.md
├─ README.md
├─ pyproject.toml
├─ .env.example
├─ .gitignore
├─ .editorconfig
├─ docs/
└─ src/
   └─ service_marketplace/
      ├─ app/
      ├─ common/
      ├─ db/
      ├─ jobs/
      └─ modules/
```

## Top-Level Responsibilities
- `docs/`: architecture and repo contract documents
- `src/service_marketplace/app/`: framework bootstrap ownership
- `src/service_marketplace/common/`: shared primitives namespace only
- `src/service_marketplace/db/`: DB infrastructure namespace only
- `src/service_marketplace/jobs/`: global Celery bootstrap namespace only
- `src/service_marketplace/modules/`: business module roots

## Layer Rules
- transport -> application
- jobs -> application
- application -> domain + persistence + other modules via `public.py`
- domain -> common only
- persistence -> db + domain + common

## What Must Not Live In Phase 1
- business logic
- DB models
- migrations
- Telegram handlers
- Celery tasks
- cross-module service interfaces

## Phase 1 Module Layout Rule
In Phase 1, each business module contains only:
- `README.md`
- `__init__.py`

All feature subpackages are deferred to Phase 2.
