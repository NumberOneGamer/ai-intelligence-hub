# 19 Incident response runbook

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Written for a solo operator. None of these steps was exercised against a live system (NOT TESTED); they are procedures based on the current code.

## Wrong or duplicate channel post
1. Set `AIH_PUB_ENABLED` unset and restart the worker (stops further posts).
2. List publications with status PUBLISH_FAILED or targets UNCERTAIN. Check the channel by hand to see whether the post exists.
3. If it exists, record the message id on the target; if not, an operator re-queues it. (An operator action for this is not built yet.)
4. Delete a wrong post in Telegram by hand and note it in the audit log.

## Bot token leaked
Revoke in BotFather, put the new token in the environment, restart. Search logs for the old token. Rotate any LLM key that shared the host.

## Suspected account takeover of dashboard
Stop `serve`, review the dashboard audit log, change the owner password with `create-owner` flow (no reset command exists, P8-F09), invalidate sessions by recreating the DB sessions table or rotating the secret.

## Payments (when enabled in a future phase)
Disable the premium config (bot refuses to start with it half set). Reconcile payments with Telegram's Star transaction list by hand. Never retry a refund blindly; refund policy is an owner decision.

## LLM spend runaway
Unset `AIH_LLM_API_KEY`, rotate the key at the provider, lower `AIH_LLM_MAX_USD`.

## Data subject request
User deletion is `/account` in the bot. Billing records are retained (owner decision pending). 

## Always
Record time, what was seen, what was done. Do not paste secrets into chat or files.
