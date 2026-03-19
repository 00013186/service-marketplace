# Phase 1 Risks

## Main Risks
- Mixing transport and domain too early
- Adding models before boundaries are fixed
- Premature cross-module interfaces
- Premature Telegram-specific coupling
- Unclear config ownership
- Repo structure that encourages cross-module writes
- `common/` becoming a utility dump
- Placeholder sprawl mistaken for progress
- Bootstrap files quietly gaining business logic
- Starting tests before structure is stable

## Rejection Criteria In Phase 1
Reject any change that adds:
- business logic
- DB models or migrations
- Telegram handlers
- Celery tasks
- tests
- feature `public.py`
- feature subpackages
