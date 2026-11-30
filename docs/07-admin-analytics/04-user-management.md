# 04 User management

Page `/users` (ADMIN, OWNER): search by numeric Telegram user id only (free text is refused), pagination (25 per page, max 100), detail page with account status, membership, entitlement, provisioning rows, notes and the billing audit trail for that user.

- The bot stores no usernames or names (ADR 0011 data minimisation), so the dashboard shows none.
- Payment payloads and charge ids are never shown to ADMIN. OWNER sees the charge id on payment detail only.
- Discrepancy flag when membership and entitlement disagree.
- Notes are append only (`admin_note`, triggers block update and delete).
- Account deletion and anonymisation are NOT implemented in the dashboard: they belong to the bot's own data-deletion path.

Tests: `tests/test_rbac_users.py` class UsersMemberships. Reads are not written to the audit log; denied reads are.
