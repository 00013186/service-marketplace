# Creation Order

## Exact Order
1. `AGENTS.md`
2. `docs/`
3. core architecture and boundary docs
4. Phase 1 execution docs
5. root bootstrap files
6. package root
7. framework bootstrap namespaces
8. feature module roots in this order:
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

## Review Gates
- Docs consistency review
- Root bootstrap review
- Package tree review
- Module README ownership review
- No-business-logic review

## Stop Before Phase 2
Do not create:
- `alembic/`
- `alembic.ini`
- `tests/`
- DB models
- repositories
- feature `public.py`
- feature subpackages
- Telegram handlers
- Celery tasks
