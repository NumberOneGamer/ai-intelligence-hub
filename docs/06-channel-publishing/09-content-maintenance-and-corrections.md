# 09 Content maintenance and corrections

Triggers: tool availability changes, pricing changes, free-plan changes, licensing changes, discontinuation, broken
links, incorrect claims, outdated media, editorial corrections.

`pub_correction` records: publication, previous version, corrected version, reason, reviewer, action
(EDIT_TELEGRAM, NEW_POST, RETRACT, NONE), Telegram message reference, status, timestamps. The original publication
row and full history are preserved; nothing is silently overwritten.

Workflow for a critical wrong claim:
1. **Flag** - `flag_and_pause(reviewer, publication, reason)` records PUBLICATION_FLAGGED.
2. **Notify** - the responsible editor is the reviewer on the approval; the flag event plus history make ownership
   visible in the admin views (notification delivery is an ops task, documented in the runbook).
3. **Pause related** - every other SCHEDULED/QUEUED publication sharing a subject tool or workflow is CANCELLED
   pending review (tested).
4. **Correct or retract** - `correct(..., new_body=...)` creates a new content version (approvals invalidated, so the
   corrected text needs a fresh human approval before any republication); `apply_edit` pushes EDIT_TELEGRAM
   corrections to the sent channel messages; `retract` archives the publication with the reason recorded.
5. **Audit trail** - every step lands in append-only `pub_history`.

Research-side corrections stay in the Phase 3 engine (claims are superseded, never edited); a corrected claim
expires eligibility, which blocks future publications about the tool at approval time.
