# Phase 1 Acceptance Checklist

## Must Exist
- Root repo files defined in `phase1_file_plan.md`
- All docs defined in `phase1_file_plan.md`
- Package root and bootstrap ownership files
- All locked MVP module roots with only `README.md` and `__init__.py`

## Must Not Exist Yet
- `alembic/`
- `alembic.ini`
- `tests/`
- DB models
- repositories
- feature `public.py`
- feature subpackages
- Telegram handler files
- Celery task files

## Structure Consistency Checks
- `src/service_marketplace/` is the only Python package root
- Module list matches the locked MVP contract exactly
- Module root files contain only structural content
- `app/`, `common/`, `db/`, `jobs/`, and `modules/` are separated namespaces

## Boundary Checks
- No feature module imports another feature module yet
- No feature module contains ORM models or handlers
- No file defines business rules or state transitions yet

## Done Definition
Phase 1 is complete only when the repository tree matches the approved plan and still contains no business implementation.
