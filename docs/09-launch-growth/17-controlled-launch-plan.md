# 17 Controlled launch plan

Every stage needs the owner's explicit authorization for that stage. None is authorized today.

| Stage | Audience | Entry requirements | Exit criteria | Status |
|---|---|---|---|---|
| A Internal validation | Owner and testers he names | Dev bot token, copy of DB, labelled test content, no payments | Walkthrough in doc 03 passes with screenshots; support flow dry-run | **READY FOR OWNER AUTHORIZATION** (preparation done; needs support contact and owner admin id) |
| B Private beta | 3 to 5 people the owner approves | L-01, L-02, L-03, L-04, L-06 fixed and tested; real minimal Stars end-to-end test approved by owner; beta terms; backup and restart in place; rollback plan (stop sales, refund, remove access); at least the minimum content in doc 04 | No payment or access failure; five feedback answers per tester | **BLOCKED** |
| C Controlled public launch | Public | Phase 8 gate satisfied; billing production ready; approved price and legal-reviewed terms; verified content; support ready; monitoring and backups run; channel separation verified live; no critical blocker | First members served without incident | **BLOCKED** |
| D First 10 to 15 members | Members | Stage C done | Feedback, onboarding, payment reliability, retention signals; do not scale marketing before reading them | not started |

Rollback plan outline: set sales off, set `AIH_PUB_ENABLED` unset, refund pending or duplicate payments, revoke invites, post a short status note, review the incident.

Authorization record: each stage needs a dated owner message naming the stage. A brief or report is not authorization.
