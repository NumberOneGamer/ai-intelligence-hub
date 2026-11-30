# 09 Security and threat model

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Threats covered in mocked tests: forged payload, wrong payer/currency/amount, charge replay, duplicate checkout/receipt, cross-user refund/cancellation, unauthorized grant/revocation/refund, backend expiry, forwarded link, DB rollback, and sensitive transport errors. Parameterized SQL handles inputs. Payloads are random and unique, not evidence supplied by users. Payment identity fields and audits have database guards.

Admin methods check exact numeric Telegram IDs. Low-level membership grant/suspend/reinstate and refund review/process also enforce the configured allowlist. These are trusted in-process services, not a network endpoint: accepting actor_id from an untrusted request without authenticated dispatcher context would be unsafe. Database credentials grant privileged write access and must be protected.

Secrets: no real token read; environment token remains hidden in repr and redacted in logs; sensitive API errors are recorded by error code rather than raw provider text. No credentials committed. Invite links are stored only to revoke them and excluded from normal admin views.

Remaining risks: durable update receipt and polling acknowledgement, single-worker concurrency, external outcome ambiguity, full refund-policy validation, backend corruption reconciliation, retention/privacy, hostile malformed join-update shapes, and account-deletion wording. Checkout is deliberately blocked until these are addressed. Never deploy this as production-ready.
