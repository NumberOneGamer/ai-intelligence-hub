# 19 Launch risk register

Likelihood and impact: L, M, H (judgement, not measured). Owner of every risk: the owner (solo operator) unless noted.

| ID | Risk | Likelihood | Impact | Severity | Detection | Mitigation | Contingency | Blocks launch |
|---|---|---|---|---|---|---|---|---|
| R-01 | Payment failures or lost payment events | H today | H | **Critical** | Daily reconciliation of Telegram Stars list vs billing records | Fix L-01, L-02, L-04 | Refund and manual grant | **Yes** |
| R-02 | Missing Premium access after payment | M | H | High | Support ticket, join log | Live provisioning test, retry invite | Manual invite, refund | **Yes** |
| R-03 | Incorrect entitlement state | M | H | High | Reconciliation, dashboard | Tests, expiry worker | Manual correction | **Yes** |
| R-04 | Expiration worker failure | H today (none deployed) | M | High | Alert if no run in 2 hours | Deploy scheduler (L-03) | Run by hand, read-time check still ends access | **Yes** |
| R-05 | Publishing failure or uncertain post | M | M | Medium | Publication status | Reconciliation action (OD-18) | Fix by hand | Before live posts |
| R-06 | Incorrect content | M | H (trust) | High | Reader reports, re-verification | Verification rules, no VERIFIED automation | Same-day correction | no (process) |
| R-07 | Outdated pricing info | H | M | Medium | 14-day re-check | Date every fact | Correct in public | no |
| R-08 | Research source failure | M | L | Low | Fetch errors | Manual path | Delay post | no |
| R-09 | Telegram API outage | L | M | Low | Health check | Retry, at-most-once for posts | Wait, announce | no |
| R-10 | Database failure | L | H | High | Health, integrity check | Daily backup, restore drill | Restore | **Yes** (no backup) |
| R-11 | Credential compromise | L | H | High | Unusual bot activity | Vault, rotate, no secrets in repo (scanned in Phase 8) | Revoke in BotFather | no |
| R-12 | Admin account compromise | L | H | High | Dashboard audit | TLS, lockout decision P8-F09 | Rotate, review log | Before dashboard exposure |
| R-13 | Privacy incident | L | H | High | Report | Data minimisation (ADR 0011), Git author email decision | Notify per law | **Yes** (terms review) |
| R-14 | Low acquisition | H | M | Medium | Weekly starts | Experiments | Extend beta, change channel | no |
| R-15 | Poor conversion | M | M | Medium | Funnel | Offer review | Adjust offer after feedback | no |
| R-16 | High churn | M | M | Medium | Renewal rate | Useful content | Ask why | no |
| R-17 | Unsustainable editorial workload | H | H | High | Hours log versus 8.5 | Skip rule, lower cadence | Pause Premium posts | no |
| R-18 | Unexpected infrastructure costs | L | L | Low | Monthly bill | Cap, no paid services | Move host | no |
| R-19 | Bot username confusable (lowercase L) | M | M | Medium | User reports | Link instead of spelling, consider change | Rename via BotFather (owner action) | no |
| R-20 | Repo is public with the git author email in history | M | M | Medium | n/a | Decide OD-20 before going private | History rewrite | no |
| R-21 | Owner lost access to his LinkedIn | known | L | Low | n/a | Do not rely on LinkedIn | Skip channel | no |
