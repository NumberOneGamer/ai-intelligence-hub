# 0010 - Premium access abstraction

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it.

## Context

Phase 4 must keep premium material out of reach without payments. Phase 5 will add real entitlements.

## Decision proposed

One class, `AccessPolicy`, decides full access. It asks an `EntitlementProvider`. Phase 4 ships `NoEntitlements` (always false). Enforcement lives in the content query service, so a forged callback or command gets the same answer as a button. A development-only fixture (`AIH_DEV_PREMIUM_USER_IDS`) exists for manual tests and is refused unless `AIH_ENV=development`.

## Consequences

- Phase 5 replaces the provider only.
- The development fixture is not an entitlement system and must never be enabled in production; configuration enforces this.

## If rejected

Move the check where the owner prefers; the tests in `PremiumAccessEnforcedServerSide` describe the required behaviour.
