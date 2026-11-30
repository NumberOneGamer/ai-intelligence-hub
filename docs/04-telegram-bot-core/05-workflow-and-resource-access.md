# 05 - Workflow and Resource Access

Status: Phase 4 | Code: `content.py`, `screens.workflow`, `screens.resources`

## 1. Workflows

Source: tables `workflow`, `workflow_step`, `workflow_tool` (assumption TA-3, mirrors Phase 2 doc 03). Eligibility: editorial APPROVED or PUBLISHED, not illustrative, verification VERIFIED or PARTIALLY_VERIFIED, and every REQUIRED tool is itself publishable under [04](04-tool-discovery-and-search.md). A workflow that needs an unpublished tool is hidden.

Shown: title, difficulty, category, problem, expected outcome, audiences, tools with role, accounts needed, estimated time, cost, limitations, alternatives, verification status, steps.

Honesty labels:

- If `tested_at` is empty: "Documented but NOT executed by AIH. The steps have not been tested."
- If set: "Tested by AIH editors on <date>."
- Time estimate says "from an editor test run" only when `time_basis` is EDITOR_TEST_RUN, otherwise "estimate, not measured".
- Cost uses the three Phase 2 values and never invents a price.

The workflow list supports pagination; category filtering is available through callback `wl:<category>:<page>` and the content service, and the menu entry opens the all-categories list.

## 2. Free resources

Source: table `resource`. Eligibility: PUBLIC access, approved, not illustrative, verified or partially verified, https URL, and a non-empty source note. Kinds are kept separate and labelled: completely free, free tier (limits apply), free trial (time limited), open source, freemium, free learning resource, free template, free tutorial. The bot never writes "unlimited". Each item shows its source note, verification status and check date.

The Free menu also links to the tool lists Free, Free plan and Open source, which come from tools under the rule in [04](04-tool-discovery-and-search.md).

## 3. Premium previews

Table `premium_preview` holds teaser text only (800 characters at most, enforced by a CHECK). Kinds: sample workflow, example comparison, premium feature, member benefit. Premium workflows appear in the preview list with a Premium label. Details in [06](06-content-access-control.md).

## 4. Current state

All three content tables are empty in the real database. The bot shows empty states: "No workflows are published yet", "No resources are published yet", "No previews are published yet". Nothing is invented.
