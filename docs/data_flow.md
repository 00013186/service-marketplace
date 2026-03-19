# Data Flow

## Client Creates Order
1. `telegram_gateway` receives the update.
2. The update is deduplicated.
3. Actor is resolved through `identity`.
4. `orders` validates category and district through `catalog`.
5. `orders` persists the order and writes audit events.
6. `orders` opens the order for offers.
7. `dispatch` computes eligible masters, creates batch 1, creates offers, and enqueues notifications.

## System Dispatches Order Offers
1. `dispatch` verifies the order is still open.
2. `masters` returns eligible ranked candidates.
3. `dispatch` creates a batch with up to 10 offers.
4. `notifications` enqueues Telegram offer messages.
5. If the batch expires, `dispatch` creates the next batch from remaining masters.

## Master Accepts Order
1. `telegram_gateway` receives the callback.
2. `dispatch` starts a DB transaction.
3. `dispatch` locks and rechecks order, offer, and master eligibility.
4. `dispatch` creates the active assignment.
5. `orders` marks the order `assigned` and stores the inactivity deadline.
6. Remaining offers are closed.
7. Audit events and notifications are written.

## Inactivity Penalty Triggers
1. A background job scans overdue `assigned` and `in_progress` orders.
2. `penalties` loads the configured inactivity rule and rechecks state inside a transaction.
3. `penalties` records the penalty and reliability delta.
4. `dispatch` revokes the assignment.
5. `orders` reopens the order for offers.
6. `dispatch` creates the next eligible batch.
7. `notifications` enqueues operational and user-facing messages.

## Client Leaves Review
1. `telegram_gateway` receives the review action.
2. `reviews` verifies the order is completed and the client owns it.
3. `reviews` creates or updates the review container.
4. `reviews` appends a new review version.
5. `masters` refreshes the public rating projection from approved versions only.
6. Audit events are written.
