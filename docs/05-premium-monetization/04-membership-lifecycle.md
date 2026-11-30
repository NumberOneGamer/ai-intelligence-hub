# 04 Membership lifecycle

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

UTC server time controls access. INACTIVE means no checkout or paid period. PENDING_PAYMENT means a first unpaid checkout. ACTIVE and EXPIRING_SOON mean a paid live period. CANCELLED keeps access until the paid expiry but stops warning reminders. EXPIRED has no access. REFUNDED represents a refund policy's withdrawal. SUSPENDED is an admin hold.

Allowed service transitions (self-transition ACTIVE covers early renewal):
```
INACTIVE -> PENDING_PAYMENT, ACTIVE, SUSPENDED
PENDING_PAYMENT -> INACTIVE, ACTIVE, SUSPENDED
ACTIVE -> ACTIVE, EXPIRING_SOON, EXPIRED, CANCELLED, REFUNDED, SUSPENDED
EXPIRING_SOON -> ACTIVE, EXPIRED, CANCELLED, REFUNDED, SUSPENDED
CANCELLED -> ACTIVE, EXPIRED, REFUNDED, SUSPENDED
EXPIRED -> ACTIVE, REFUNDED, SUSPENDED
REFUNDED -> ACTIVE, SUSPENDED
SUSPENDED -> ACTIVE, EXPIRED, REFUNDED, INACTIVE
```
The schema checks state values; service functions check transitions. Arbitrary direct SQL by a database owner remains privileged and is not an admin interface.

First activation starts at server now. Early renewal extends the old expiry. Late renewal starts at now. Duration is exact configured days, not a calendar month. The 30-day value is a configurable provisional default, requiring owner review. A receipt during suspension preserves purchased time but does not unsuspend access.

`run_expiration` is repeatable and creates warning/revocation jobs once per expiry. Entitlement reads enforce expiry even when maintenance is late. `Billing.maintain` executes one cycle, but no scheduler or service was installed. Cancellation is not a refund. Manual renewal and cancellation semantics await approval before live use.
