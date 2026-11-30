# 03 Content eligibility and approval

## Eligibility (evidence gate)

`aihpub.eligibility` checks, per subject, at approval time:

- the tool/workflow record exists;
- `is_illustrative = 0` (fixtures are never publishable);
- editorial review complete: `editorial_status` in (APPROVED, PUBLISHED);
- `verification_status` in (VERIFIED, PARTIALLY_VERIFIED);
- a VERIFIED, unexpired `description` claim exists;
- a VERIFIED, unexpired pricing claim exists (`pricing_details*` or `free_plan_available`) - pricing claims need
  sufficient current evidence, and expiry is checked against the server clock;
- no unresolved DISPUTED claim on a critical field (`pricing_details`, `free_plan_available`, `availability_status`);
- workflows additionally require every REQUIRED tool to be publishable;
- subject-count rules per content type (e.g. comparisons need 2-6 tools).

PROPOSED, UNKNOWN and DISPUTED claims are never presented as verified, and no fake VERIFIED records are created to
fill channels. `eligible_subjects()` returns the honest queue; on the real Phase 3 data (13 tools, 0 VERIFIED
claims, all RESEARCHING) it is empty. Tested in `test_real_research_state_gives_an_honest_empty_queue`.

## Approval records (brief 6.1)

`pub_approval` stores: publication, reviewer Telegram id, approved version, body SHA-256, audience, evidence
references (JSON), quality-check results (JSON), notes, timestamp, and status (ACTIVE/INVALIDATED/REVOKED). At most
one ACTIVE approval per publication (partial unique index). Material change -> INVALIDATED. The worker re-verifies
version + hash + audience against the live row before every send, so a revoked or stale approval cannot publish.
