# telegram_gateway

- Responsibility: Telegram webhook transport, update parsing, routing, and thin client/master handlers only.
- Owned entities: `processed_telegram_updates`
- Allowed dependencies in Phase 5: boundary-safe reads for actor resolution and catalog/status presentation, plus service calls through `orders/public.py`, `dispatch/public.py`, and `fulfillment/public.py` if needed.
- Forbidden dependencies: other modules' `persistence`, `domain`, `transport`, or ORM models.
- Planned subdirectories: `application/`, `transport/`, `persistence/`
- Phase 5 status: webhook-only Telegram transport foundation, with business logic kept in existing application/domain services.