# 01 Monetization architecture

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Phase 4 owns the bot, user profiles, content queries and transport. Phase 5 adds services in that package, using the same connection, never a second database or user model. `Billing` is an offline composition root. It is NOT imported by `app.py`. `store.open_db` does NOT migrate billing tables. No runtime payment handlers were installed.

Flow under test:
```
pending record -> mocked precheckout -> mocked successful payment
  -> transaction [payment + membership + entitlement + audit + outbox]
  -> mocked outbox [invite or notify or revoke]
```
The existing `AccessPolicy(EntitlementProvider)` accepts `MembershipEntitlements` without modifying the content engine. This seam is tested, not enabled in the running bot.

The dependency gate prevents deployment: Phase 4 owner acceptance is not established by its report. ADRs 0002-0012 are Proposed, not approved. New decisions in ADRs 0013-0014 remain Proposed. The working Phase 4 dev-bot process was not touched.
