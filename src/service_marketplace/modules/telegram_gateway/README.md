# telegram_gateway

- Responsibility: Telegram webhook and callback transport only.
- Owned entities in Phase 2: `processed_telegram_updates`
- Allowed dependencies: `identity`, `orders`, `dispatch`, `fulfillment`, `reviews`, `admin`, `notifications`, `audit`
- Forbidden dependencies: other modules' future `persistence`
- Planned subdirectories: `application/`, `transport/`, `persistence/`
- Phase 2 status: persistence foundation only, no transport handlers yet
