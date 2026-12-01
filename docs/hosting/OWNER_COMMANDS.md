# Owner control from Telegram (Worker build)

Owner = ONE numeric Telegram id in the Worker var `OWNER_TELEGRAM_ID`. No admins. Usernames are never compared. If the var is unset, nobody is the owner (fail closed). Only a private chat with the bot counts. For anyone else these commands are not recognised at all (the bot says unknown command), so strangers cannot see that they exist.

| Command | What it does |
| --- | --- |
| /admin | list commands |
| /status | users (active 7d, blocked), premium members, payments by state, refunds, outbox health, published tools, whether billing/refunds are on |
| /users | 15 most recent user ids |
| /payments <user_id> | payments and membership of one user |
| /grant <user_id> [days] | give premium (default 30, max 366), source ADMIN_GRANT, audited, notifies the user |
| /revoke <user_id> | end premium now, audited, queues channel removal |
| /refund <payment_id> [reason] | refundStarPayment through Telegram. Needs `REFUNDS_ENABLED=true`. Idempotent. Removes that payment's days; revokes access if nothing is left |

Refund rules: not called complete until Telegram returns true; a timeout/5xx leaves it PROCESSING (outcome unknown) and the bot never retries by itself; a definite Telegram error marks it FAILED and the owner may run it again; the payment row is kept as REFUNDED; every step writes an audit row.

There is no broadcast feature, so there is nothing to switch off.

## Existing web admin dashboard (admin-dashboard/, Phase 7)
Python standard-library web app with roles, sessions and audit, built for the old SQLite bot database. Not deployed. It needs a server that stays online and its own login hardening; free hosting for that was not chosen, and it does not read the Cloudflare D1 database without an adapter (not written). So for now the Telegram commands above are the simplest control path. NOT VERIFIED: the dashboard against D1.

## Not verified
- Live refund against real Telegram Stars (only unit tests with a fake Telegram, and the planned test-environment run).
- Whether Telegram refuses a refund when the bot's Stars balance is too low.
