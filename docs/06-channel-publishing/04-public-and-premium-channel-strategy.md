# 04 Public vs Premium channel strategy

**Public channel** builds trust: tool discoveries, selected workflows, free resources, education, occasional Premium
previews, pointers to the bot. It must be genuinely useful without becoming repetitive Premium advertising.

**Premium channel** carries the paid value: detailed research, extensive workflows, implementation guides, in-depth
comparisons, curated collections, research briefs, advanced tutorials. It must be meaningfully deeper than the
public posts, not the same post with a label.

## Separation mechanics (enforced at the backend, never by buttons)

- Every publication has exactly one audience: PUBLIC or PREMIUM. Missing/invalid audience -> BLOCKED, never PUBLIC.
- Targets derive from audience in `PublishingService._ensure_targets`: PUBLIC -> public channel (plus the Premium
  channel only when an editor explicitly sets `also_premium`, which is safe because free content may go to members);
  PREMIUM -> Premium channel only. `edit` refuses `also_premium` on PREMIUM content.
- A `CHECK` constraint plus the service layer reject any other audience value.
- The worker compares the approval's recorded audience with the live row; tampering cancels the job (tested).
- The Premium channel id never appears in rendered bodies (quality check at draft, edit, approval and pre-send) and
  is masked in admin views and history metadata.
- Premium membership is no substitute for editorial approval, and editorial approval never grants membership:
  publishing writes no billing tables, and the Phase 5 entitlement service remains the only authority for paid access.
