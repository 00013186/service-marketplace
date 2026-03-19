# identity

- Responsibility: actor identity, Telegram account binding, client profile resolution.
- Owned entities in Phase 2: `users`, `telegram_accounts`, `client_profiles`
- Allowed dependencies: `audit`
- Forbidden dependencies: feature persistence outside this module
- Planned subdirectories: `application/`, `domain/`, `persistence/`, `queries/`
- Phase 2 status: persistence foundation only, no services yet
