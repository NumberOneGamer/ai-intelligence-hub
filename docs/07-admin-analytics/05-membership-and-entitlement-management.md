# 05 Membership and entitlement management

Views: all, active, expiring (7 days), expired, cancelled. Expiry is computed against the clock, so a row with a stale ACTIVE status past `expires_at` is shown expired.

Actions (ADMIN, OWNER; reason plus confirmation; audited in `admin_audit` and in `billing_audit_event` by the service): manual grant (days), suspend, reinstate. All go through `AdminService`; entitlement is kept consistent by that service.

Plan terms (price, duration) are Phase 5 PROPOSED values and the page says so. Dashboard code does not create plans or change prices. No new tiers.

Provisioning of channel access (invite links) is shown as status only; links are never displayed.
Tests: UsersMemberships tests for filters, grant, suspend and reinstate, missing reason, unauthorised, discrepancy.
