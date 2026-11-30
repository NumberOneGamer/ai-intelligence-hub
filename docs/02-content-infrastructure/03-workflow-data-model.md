# 03 - Workflow Data Model

Status: Phase 2 draft v1.0 | Depends on: [02](02-tool-data-model.md), [04](04-categories-and-taxonomy.md) | Used by: [07](07-editorial-workflow.md), [08](08-content-templates.md), [12](12-database-and-implementation-spec.md)

A **workflow** is a repeatable, step-by-step method that uses one or more tools to reach a stated outcome for a defined audience. It is the core of the practical value in Phase 1 ("ready-to-use workflows"). A list of tools is not a workflow. A workflow must produce a concrete output that someone can check.

Field classes (F, E, S) and requirement codes (R, A, P, C, O) are the same as in [02](02-tool-data-model.md) section 1.

## 1. Field specification

| Field | Type | Req | Class | Validation | Allowed values | Example | Explanation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `workflow_id` | string | R | S | `^WF-[0-9]{4,6}$`, unique, immutable | Generated | `WF-0001` | |
| `title` | string | R | E | 10-90 chars, starts with a verb or states an outcome, no hype words | Free text | `Turn a recorded interview into a blog draft and a slide summary` | |
| `slug` | string | R | S | Same rule as tool slug | | `interview-to-blog-and-slides` | |
| `summary` | string | R | E | 60-240 chars | | `Transcribe locally, draft with an AI writer, then build slides.` | Short summary for bot lists. |
| `problem_solved` | string | R | E | 40-300 chars, describes a task the audience already has | | `Creators who record interviews spend hours turning audio into publishable pieces.` | |
| `target_audiences` | enum[] | R | E | 1-3 items from the audience enum in [04](04-categories-and-taxonomy.md) | | `["CREATOR","FREELANCER"]` | |
| `primary_category` | enum | R | E | One primary slug | | `productivity` | |
| `difficulty` | enum | R | E | `BEGINNER`, `INTERMEDIATE`, `ADVANCED` (definitions in [04](04-categories-and-taxonomy.md)) | | `ADVANCED` | |
| `expected_outcome` | string | R | E | 20-200 chars, observable result | | `A 600-900 word draft and a 6-slide deck, both reviewed by you before use.` | |
| `required_tools` | object[] | R | S | Derived from `workflow_tool` rows with `role = REQUIRED`; 1-6 items | | see section 3 | |
| `optional_tools` | object[] | O | S | Derived from `workflow_tool` with `role = OPTIONAL` | | | |
| `required_accounts` | object[] | R | F | One item per required tool that needs an account or paid plan: `{tool_id, minimum_plan_type, claim_id}`; `minimum_plan_type` in `NONE`, `FREE`, `TRIAL`, `PAID` | | `[{"tool_id":"TL-0004","minimum_plan_type":"NONE","claim_id":"CLM-000041"}]` | Prevents recommending a workflow that needs a paid plan without saying so. |
| `steps` | object[] | R | E | 3-12 `workflow_step` rows, ordered, see section 2 | | | |
| `inputs` | object[] | R | E | 1-6 items `{name, description, format}` | | `[{"name":"Interview audio","description":"Single speaker or two speakers","format":"mp3 or wav"}]` | What the user must have first. |
| `outputs` | object[] | R | E | 1-6 items `{name, description, format}` | | `[{"name":"Blog draft","description":"600-900 words","format":"text"}]` | |
| `example_prompts` | object[] | A | E | 1-5 items `{step_number, prompt_text, note}`; prompt text must contain placeholders in `[BRACKETS]` for user data; no personal data | | see example | Prompts are editorial text. Must not claim a guaranteed result. |
| `estimated_time_minutes` | object | R | E | `{min, max}` integers, 1 to 480, `min <= max`. Must come from an editor test run or be labelled `ESTIMATE` | | `{"min":45,"max":90,"basis":"EDITOR_TEST_RUN"}` | `basis` in `EDITOR_TEST_RUN`, `ESTIMATE`. Premium workflows need `EDITOR_TEST_RUN` (Phase 1 "tested before recommended"). |
| `cost_considerations` | object | R | F | `{minimum_cost_status, notes}`; `minimum_cost_status` in `FREE_POSSIBLE`, `PAID_REQUIRED`, `UNKNOWN`. Derived from tool plans. | | `{"minimum_cost_status":"PAID_REQUIRED","notes":"SlideForge step needs a paid plan or an active trial."}` | Never gives a price unless taken from verified plan rows. |
| `limitations` | object[] | R | F or E | 1-6 items `{text, basis, claim_id or evaluation_id}` as in tool model | | `[{"text":"Local transcription is slow on laptops without a GPU.","basis":"EDITORIAL_OBSERVATION","evaluation_id":"EV-0002"}]` | |
| `alternatives` | object[] | O | E | 0-5 items `{tool_id or workflow_id, why}` | | `[{"tool_id":"TL-0002","why":"Other writing tools can replace step 2 for short pieces."}]` | |
| `source_refs` | string[] | A | S | Derived from claims of all linked tools plus workflow-specific claims | | `["SRC-0005"]` | |
| `test_record_id` | string | A | S | FK to a `test_record` (date, tester, tool versions, result notes); required for premium | | `TST-0001` | Direct testing evidence ([06](06-source-registry-and-verification.md)). |
| `research_status` | enum | R | S | As in tool model | | `COMPLETE` | |
| `verification_status` | enum | R | S | As in tool model, derived from linked claims and the test record | | `PARTIALLY_VERIFIED` | |
| `last_verified_at` | datetime | A | S | Oldest of: linked tool claims used by steps, workflow claims, test record date | | `2026-11-20T10:00:00Z` | |
| `next_review_at` | datetime | A | S | Earliest of linked tool `next_review_at` and `last_verified_at` + 90 days | | `2027-02-18T10:00:00Z` | |
| `editorial_status` | enum | R | S | Pipeline state, see [07](07-editorial-workflow.md) | | `DRAFT` | |
| `is_illustrative` | boolean | R | S | As in tool model | | `true` | |
| `created_at`, `updated_at`, `archived_at` | datetime | R, R, O | S | As in tool model | | | |

## 2. Workflow step sub-model (`workflow_step`)

| Field | Type | Req | Validation | Example |
| --- | --- | --- | --- | --- |
| `step_id` | string | R | `^WFS-[0-9]{6}$` | `WFS-000101` |
| `workflow_id` | string | R | FK | `WF-0001` |
| `position` | integer | R | 1..N, unique per workflow, contiguous | `1` |
| `title` | string | R | 5-80 chars, starts with a verb | `Transcribe the audio on your computer` |
| `instruction` | string | R | 20-800 chars; one action per step; no outcome promise | see example |
| `tool_id` | string | C | FK; each step uses at most one tool; steps with `null` are manual steps | `TL-0004` |
| `expected_result` | string | R | 10-200 chars; something the user can see | `A text file with one line per spoken segment.` |
| `check` | string | O | A quick self-check to catch AI errors | `Spot-check three names and numbers against the audio.` |
| `human_review_required` | boolean | R | Must be `true` for any step that produces content to be published or sent to a third party | `false` |
| `estimated_minutes` | integer | O | 1-240 | `15` |

## 3. Workflow-tool relationship (`workflow_tool`, many-to-many)

| Field | Type | Req | Validation | Example |
| --- | --- | --- | --- | --- |
| `workflow_id` | string | R | FK, part of PK | `WF-0001` |
| `tool_id` | string | R | FK, part of PK | `TL-0004` |
| `role` | enum | R | `REQUIRED`, `OPTIONAL`, `ALTERNATIVE` | `REQUIRED` |
| `used_in_steps` | integer[] | R | Positions that exist in `workflow_step` | `[1]` |
| `minimum_plan_type` | enum | R | `NONE`, `FREE`, `TRIAL`, `PAID` | `NONE` |
| `tested_version_note` | string | A | Product version or date the editor tested, 1-80 chars | `Tested 2026-11-20 (ILLUSTRATIVE)` |

Integrity rules:

- **W-1** Every `tool_id` referenced by a step must exist in `workflow_tool` with `role` `REQUIRED` or `OPTIONAL`, and `used_in_steps` must include that step.
- **W-2** A workflow can reach `APPROVED` only if every `REQUIRED` tool is at `PUBLISHED` or `APPROVED`, `verification_status` is not `EXPIRED` or `DISPUTED`, and its availability is not `SHUT_DOWN` or `DEPRECATED`.
- **W-3** When a linked tool becomes `OUTDATED`, `SUSPENDED` or `ARCHIVED`, the workflow moves to `OUTDATED` (see [10](10-content-lifecycle-and-maintenance.md)).
- **W-4** Cost: if any required tool needs `PAID`, `cost_considerations.minimum_cost_status` must be `PAID_REQUIRED`. If any is `UNKNOWN`, the status is `UNKNOWN` and the workflow cannot be called "free".
- **W-5** `estimated_time_minutes.basis = EDITOR_TEST_RUN` requires a `test_record`.

## 4. Example workflow (ILLUSTRATIVE): WF-0001

Uses three tools from [02](02-tool-data-model.md): LocalScribe (open source), DraftPilot (freemium), SlideForge (paid). Names and tool behaviour are fictional. Test results below are **placeholders**, not real tests.

```json
{
  "workflow_id": "WF-0001",
  "title": "Turn a recorded interview into a blog draft and a slide summary",
  "slug": "interview-to-blog-and-slides",
  "summary": "Transcribe locally, draft with an AI writer, then build a short deck.",
  "problem_solved": "Creators who record interviews spend hours turning audio into publishable pieces.",
  "target_audiences": ["CREATOR", "FREELANCER"],
  "primary_category": "productivity",
  "difficulty": "ADVANCED",
  "expected_outcome": "A 600-900 word draft and a 6-slide deck, both reviewed by you before use.",
  "required_accounts": [
    {"tool_id": "TL-0004", "minimum_plan_type": "NONE"},
    {"tool_id": "TL-0002", "minimum_plan_type": "FREE"},
    {"tool_id": "TL-0003", "minimum_plan_type": "TRIAL"}
  ],
  "inputs": [{"name": "Interview audio", "description": "One or two speakers, clear audio", "format": "mp3 or wav"}],
  "outputs": [
    {"name": "Blog draft", "description": "600-900 words", "format": "text"},
    {"name": "Slide deck", "description": "6 slides", "format": "presentation file"}
  ],
  "estimated_time_minutes": {"min": 45, "max": 90, "basis": "ESTIMATE"},
  "cost_considerations": {"minimum_cost_status": "PAID_REQUIRED", "notes": "Slide step needs an active trial or a paid plan; price to verify."},
  "limitations": [
    {"text": "Local transcription speed depends on the user's hardware.", "basis": "EDITORIAL_OBSERVATION"},
    {"text": "AI drafts can misquote speakers; names and figures must be checked against the audio.", "basis": "EDITORIAL_OBSERVATION"}
  ],
  "research_status": "COMPLETE",
  "verification_status": "UNVERIFIED",
  "editorial_status": "DRAFT",
  "is_illustrative": true
}
```

Steps (ILLUSTRATIVE):

| Pos | Title | Tool | Instruction | Expected result | Human review |
| --- | --- | --- | --- | --- | --- |
| 1 | Transcribe the audio on your computer | TL-0004 LocalScribe | Run the transcription command on your audio file and save the text output. | A text file of the interview | No |
| 2 | Check the transcript | none (manual) | Listen to three sections and fix names, numbers and product names in the text. | A corrected transcript | Yes |
| 3 | Draft the post | TL-0002 DraftPilot | Paste the corrected transcript. Use prompt 3a (below) to produce an outline, then a draft in your own tone. | A 600-900 word draft | Yes |
| 4 | Edit and fact-check | none (manual) | Remove claims not said in the interview. Check every quote against the transcript. | A final text | Yes |
| 5 | Create slides | TL-0003 SlideForge | Paste the outline from step 3 and generate a 6-slide deck. Edit text on each slide. | An editable deck | Yes |
| 6 | Final read-through | none (manual) | Read the deck and post once, aloud. Fix anything you would not say. | Ready-to-publish files | Yes |

Example prompt (step 3, editorial text, ILLUSTRATIVE):

```
You are helping me write a blog post from an interview transcript.
Audience: [AUDIENCE]. Goal: [GOAL OF THE POST].
Using only the transcript below, write an outline with 4-5 headings.
Do not add facts that are not in the transcript. Mark any unclear passage with [CHECK].
Transcript: [PASTE TRANSCRIPT]
```

`workflow_tool` rows:

| workflow_id | tool_id | role | used_in_steps | minimum_plan_type |
| --- | --- | --- | --- | --- |
| WF-0001 | TL-0004 | REQUIRED | [1] | NONE |
| WF-0001 | TL-0002 | REQUIRED | [3] | FREE |
| WF-0001 | TL-0003 | REQUIRED | [5] | TRIAL |

Why this example passes the design: it has manual review steps (W-1), a stated cost (W-4), limitations tied to editorial observation, and cannot be promoted from `DRAFT` until step timings come from a real test run and a `test_record` exists (W-5).

## 5. Verification of workflows

A workflow is verified when:

1. Every tool claim it relies on is `VERIFIED` and not expired ([06](06-source-registry-and-verification.md)).
2. An editor has run all steps and recorded a `test_record` (date, tester, tool versions or dates, what worked, what failed, time taken).
3. The prompts were tested and the result was reviewed by a human.

If a workflow was not tested, it can be published only as an "untested idea" under the Free Resource template ([08](08-content-templates.md) template 7) with that label. It cannot be sold as a premium workflow.
