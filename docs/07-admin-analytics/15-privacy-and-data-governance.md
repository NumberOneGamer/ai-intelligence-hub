# 15 Privacy and data governance

Draft for owner review, NOT legal advice; the Phase 6 terms and privacy draft still needs legal review.

- Personal data in the dashboard: Telegram numeric user ids, membership and payment status, notes written by admins. No usernames, names, message content or payload.
- Minimisation: ADR 0011 stays; the dashboard stores no copy of user data beyond `admin_note`.
- Access: role-limited, audited changes, exports capped and audited.
- Secrets: the bot token is read from the environment only for the optional login widget and never logged or displayed; the premium channel id is masked; invite links are never shown.
- Retention: the dashboard defines no retention job. Audit and notes are kept until the owner decides (open decision). Session and login-attempt rows are not purged automatically (NOT IMPLEMENTED).
- Deletion requests: handled in the bot data path, not here.
- Synthetic data: never mixed with production; origin shown on every page.
