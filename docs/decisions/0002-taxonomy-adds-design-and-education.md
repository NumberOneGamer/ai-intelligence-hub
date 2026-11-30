# 0002 - Taxonomy adds Design and Education; category labels normalised

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 (owner-delegated: the owner asked the assistant to decide what research can settle; see docs/06-channel-publishing/16-owner-delegated-decisions-2026-12-01.md)

## Context

Phase 1 section 6 lists nine categories: writing, image, video, audio, coding, research, automation, productivity, business. The Phase 2 brief requires at least eleven, including Design and Education.

## Decision proposed

Adopt eleven primary categories with slugs `writing`, `image-generation`, `video-generation`, `audio-voice`, `coding-development`, `research-knowledge`, `automation-agents`, `productivity`, `business-marketing`, `design`, `education`. The nine Phase 1 categories map one to one to the first nine; Design and Education are new. No Phase 1 category is removed.

## Consequences

- Phase 1 text stays unchanged. This ADR extends it.
- The Phase 1 content strategy (formats, rules) is unaffected.
- Tools such as presentation generators have a home (Design) instead of stretching Business or Productivity.
- Education adds a category with no Phase 1 audience segment of its own; it is justified only for creators and freelancers who learn tools. Re-check at 50 tools (rule T-3 in [04](../02-content-infrastructure/04-categories-and-taxonomy.md)): a primary category with fewer than 5 tools should be merged.

## If rejected

Map Design to Business and Marketing or Productivity and Education to Research and Knowledge. Documents 04 and 05 and the examples would need changes (the fictional SlideForge example uses `design`).
