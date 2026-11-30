# 0011 - Bot user data minimisation and analytics

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 (owner-delegated: the owner asked the assistant to decide what research can settle; see docs/06-channel-publishing/16-owner-delegated-decisions-2026-12-01.md)

## Context

Phase 1 asks for privacy-conscious analytics and no collection of passwords or OTPs. The brief asks for minimum user data.

## Decision proposed

Store only the Telegram user id, first and last interaction, status, onboarded flag and preferences. Never store message or search text. Navigation state stays in memory. Analytics events use a whitelist of names and properties and a salted hash of the user id. Users can delete their data from the Account screen.

## Consequences

- The hash is pseudonymous while the salt sits in the same database. Anonymous aggregation would need a different design.
- No analytics retention period is set yet.
- Restart loses the back target and last search; users see "expired" messages and continue.

## If rejected

Change `schema.sql`, `users.py` and `analytics.py`; the privacy document [07](../04-telegram-bot-core/07-user-data-and-privacy.md) lists what to update.
