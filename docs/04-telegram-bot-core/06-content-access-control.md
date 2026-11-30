# 06 - Content Access Control

Status: Phase 4 | Code: `access.py`, `content.get_workflow`

## 1. Levels

`AccessLevel.PUBLIC` and `AccessLevel.PREMIUM`, stored as `access_level` on workflow and resource rows.

## 2. Rule

`AccessPolicy.can_read_full(user_id, level)`: PUBLIC is always true. PREMIUM is true only if the configured `EntitlementProvider` says the user has premium. A user id that is not a positive integer (None, 0, negative, bool, string, float) is never entitled.

Phase 4 provider: `NoEntitlements`, always false. There is no payment-based logic, no subscription state and no code that grants premium.

## 3. Where it is enforced

In `ContentService.get_workflow`. Steps and instructions of a PREMIUM workflow are not even queried unless `can_read_full` is true; the returned object holds an empty step list and only the step count. Screens render what the service returns. A hand-made callback (`w:<premium slug>`) or a command cannot get more than the service returns. Test: `test_premium_forged_callback_cannot_unlock_steps` (the secret marker never appears) and `test_premium_steps_not_returned_without_entitlement`.

PREMIUM resources are excluded from the free resource list by the query. Premium previews contain teaser text only.

## 4. Development-only fixture

For manual testing of the entitled path, `AIH_DEV_PREMIUM_USER_IDS` can list Telegram ids. It is honoured only when `AIH_ENV=development`. In production the configuration refuses to start if it is set. It is a test fixture, logs a warning, and is not an entitlement system. Test: `test_production_config_refuses_dev_fixture`.

## 5. Interface for Phase 5

Phase 5 supplies a class with `has_premium(user_id)` backed by real membership state and passes it to `AccessPolicy`. Content queries, screens and tests do not change. Phase 5 must also decide how a premium channel invite is issued; that is not designed here.

## 6. User wording

The bot never says a user is a member. The Account screen says "Free Explorer (no paid membership exists yet)". Premium screens say full premium material is not available through this bot yet and that membership cannot be bought yet. No payment confirmations of any kind exist.
