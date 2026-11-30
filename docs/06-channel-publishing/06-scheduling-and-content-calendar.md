# 06 Scheduling and content calendar

- All timestamps are stored UTC (`%Y-%m-%dT%H:%M:%SZ`). The editorial planning timezone (`AIH_PUB_TIMEZONE`) is a
  validated IANA name used for planning/display only; no final timezone is assumed for the owner.
- `schedule` requires a future UTC time; `reschedule` moves the job and resets attempts; `cancel` cancels job,
  targets and publication; `calendar` in the admin service returns date, time, content type, target, approval status,
  scheduling status and result per publication.
- The worker's due query (`status='QUEUED' AND next_attempt_at <= now`) naturally recovers missed jobs after a worker
  outage; `recover_interrupted` requeues RUNNING jobs older than `AIH_PUB_STALE_JOB_SECONDS` and normalizes their
  SENDING targets.
- Queue inspection is service-level (`AdminPublishingService.scheduled`, `.failures`, `.calendar`); the dashboard is
  Phase 7.

## Cadence (unresolved owner decision)

Phase 1 proposed a daily/weekly cadence; Phase 2 left 3-4/week vs daily unresolved. This phase does NOT resolve it.
Recommendation recorded in the decision register (document 13): start at 3-4 high-quality public posts per week,
Premium cadence tied to the ability to deliver meaningful research, both configurable. The scheduling system imposes
no cadence itself and never forces low-quality content to fill a calendar: an empty eligible queue publishes nothing.
