# 08 Publishing management

Pages: `/publishing` (queue, failed, cancelled, done, history), `/publishing/<id>` detail with approvals, targets, jobs, history, corrections, outcome wording.

Actions through `PublishingService` and `AdminPublishingService`: submit, edit, approve (this version only), revoke, schedule, reschedule, cancel job, retry job. Each needs confirmation and is audited. Editors cannot approve.

Publishing remains disabled (`AIH_PUB_ENABLED` unset). Nothing has been posted. The public channel id is shown (it is a public channel); the premium channel id is masked and the invite link is never shown. Delivery outcomes are shown only as the Phase 6 services recorded them. Live posting: NOT VERIFIED. Per-post owner OK is required before any live post (decision recorded in doc 06-channel-publishing/17).
