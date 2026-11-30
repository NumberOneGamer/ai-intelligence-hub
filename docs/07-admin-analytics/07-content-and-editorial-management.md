# 07 Content and editorial management

Content library `/content`: tools with research status, verification status, editorial status, verified over total claims, an illustrative flag. Filters: text, category, verification, sort. Tool detail and claim lists are read only. Editorial queue `/editorial`: Phase 6 publications by status, type and audience.

Editing is only through `PublishingService.edit` (which resets approval for the changed version). The dashboard never edits research data, verification status or claims. Phase 3 tools are unverified drafts; nothing here changes that.
