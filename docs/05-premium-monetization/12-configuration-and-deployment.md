# 12 Configuration and deployment

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Example placeholders are in telegram-bot/premium.env.example. No default price exists. PremiumConfig is parsed only when a positive Stars price is supplied; partial settings fail. Support contact, private numeric channel ID and admin IDs are required. Token validation still applies to the free bot.

Safety gate: Config.require_token refuses to run the bot with premium settings. This is intentional, not a deployment bug. Keep premium settings unset for the existing free Phase 4 bot. No production deployment instructions can truthfully say checkout is ready.

Before enabling: owner accepts Phase 4 and resolves ADRs; approves exact Stars amount, duration and renewal model; provides support contact; approves refund entitlement and retention policies; publishes terms/privacy and implements explicit terms acceptance; completes durable payment-update storage, handler routing and maintenance/reconciliation supervision; verifies private channel rights; runs authorized test-environment tests and reviews evidence. Only then remove the live guard in a reviewed change. Keep production off until a separate explicit launch approval.

Future database change: back up same Phase 3/4 database, test restore and migration on its copy, ensure one worker, apply additive migration, verify foreign_key_check/integrity_check and application rollback plan. No actual database or real user was changed in this phase.
