# 07 - User Data and Privacy

Status: Phase 4 | Code: `users.py`, `analytics.py`, `schema.sql` | Consistent with Phase 1 section 12 (privacy-conscious analytics, never collect passwords or OTPs)

## 1. Stored per user

| Field | Purpose | Retention |
| --- | --- | --- |
| user_id (Telegram id) | identify the user | until the user deletes |
| first_seen_at, last_seen_at | account screen, support | until deletion |
| status ACTIVE or BLOCKED | stop sending to users who blocked the bot | until deletion |
| onboarded | count onboarding once | until deletion |
| preferred categories, pricing preference | Recommended list | until deletion |

## 2. Not stored

Message text, search text, names, usernames, phone numbers, language, location, profile photos. Navigation state and the last search live in process memory only, expire after an hour, and are lost on restart.

## 3. Analytics

`bot_event` rows hold an event name, a UTC timestamp, a salted hash of the user id (16 hex characters, salt generated per database) and whitelisted properties. Properties allowed per event are listed in [10](10-analytics-event-spec.md). Query text and internal ids are not stored. The hash cannot be linked to the user without the salt, which stays in the same database, so this is pseudonymous, not anonymous. Deleting a user removes the user row and preferences; event rows keep the hash and cannot be tied to a Telegram id by anyone without the database and the id.

## 4. User control

Account screen shows exactly what is stored. Delete my data (with confirmation) removes the user row and preferences. Tested in `test_account_flow_through_bot` and `test_delete_removes_everything`.

## 5. Secrets

The bot token comes from `AIH_BOT_TOKEN` only. It is never in logs, errors or repr ([09](09-error-handling-and-reliability.md)). `.env` and key files are in `.gitignore`. A test scans the repository for token-shaped strings.

## 6. Open items for the owner

Formal privacy policy and terms are not published (Phase 1 requires /terms). The in-bot text is a plain summary and says so. A retention period for analytics rows is not decided.
