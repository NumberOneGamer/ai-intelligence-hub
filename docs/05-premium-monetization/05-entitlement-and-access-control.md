# 05 Entitlement and access control

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

MembershipEntitlements implements the existing Phase 4 provider interface. Both membership and entitlement must be live, with a future UTC expiry; membership status must be ACTIVE, EXPIRING_SOON or CANCELLED. A channel member is not thereby entitled. No callback or username grants access. The content service seam is tested through AccessPolicy.

Entitlements are updated in the activation transaction. Expiry and admin suspension remove backend access immediately. Actual Telegram removal is asynchronous and may fail, which is visible through outbox failures. Reconciliation can detect known backend-to-channel mismatches. Repair of a corrupted backend entitlement row is not automated; operator investigation is needed. The running bot deliberately retains NoEntitlements until acceptance and integration work.
