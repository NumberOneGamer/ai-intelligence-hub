# 04 - Categories and Taxonomy

Status: Phase 2 draft v1.0 | Depends on: [Phase 1 s6](../01-business-foundation.md), [ADR 0002](../decisions/0002-taxonomy-adds-design-and-education.md) | Used by: [02](02-tool-data-model.md), [03](03-workflow-data-model.md), [12](12-database-and-implementation-spec.md)

Goal: let a user find a tool by the task they want to do (Phase 1: "task-based discovery"), and let the bot filter, search and recommend with a small number of stable, non-overlapping values.

## 1. Primary categories (level 1)

Phase 1 lists nine categories (writing, image, video, audio, coding, research, automation, productivity, business). The Phase 2 brief requires eleven. The two additions (Design, Education) and the renamed labels are recorded in ADR 0002, status Proposed. Phase 1 categories are kept; none is removed.

| Slug | Label | Phase 1 name | Scope (what belongs) | Not here (go to) |
| --- | --- | --- | --- | --- |
| `writing` | Writing | writing | Text generation and editing: copy, articles, email, summarising own text, translation, grammar | Research with citations: `research-knowledge` |
| `image-generation` | Image Generation | image | Creating or editing raster images from prompts or references | Layout and brand design apps: `design` |
| `video-generation` | Video Generation | video | Creating or editing video with AI: text-to-video, avatars, AI editing assist, captions on video | Audio-only: `audio-voice` |
| `audio-voice` | Audio and Voice | audio | Speech-to-text, text-to-speech, voice cloning, music, audio cleanup | Meeting-notes workflow tools: `productivity` if the notes are the main value |
| `coding-development` | Coding and Development | coding | Code generation, review, debugging, testing, developer tooling with AI core | General agent platforms: `automation-agents` |
| `research-knowledge` | Research and Knowledge | research | Answer engines, document Q&A, literature search, knowledge bases, data analysis with sources | Writing a final piece: `writing` |
| `automation-agents` | Automation and Agents | automation | Workflow automation, agents, no-code AI pipelines, browser agents | Single-purpose features inside one app |
| `productivity` | Productivity | productivity | Notes, meetings, scheduling, task management, personal assistants | Marketing tasks: `business-marketing` |
| `business-marketing` | Business and Marketing | business | Sales, SEO, ads, customer support, analytics, finance and operations for small businesses | Pure copywriting tools: `writing` |
| `design` | Design | (new) | Layout, UI/UX, brand assets, presentations, logos, mock-ups | Raw image generation: `image-generation` |
| `education` | Education | (new) | Learning tools, tutoring, study aids, course creation | General research: `research-knowledge` |

## 2. Subcategories (level 2)

A subcategory belongs to exactly one primary. Each tool has 0 or 1 subcategory. List is closed; additions follow section 10.

| Primary | Subcategories (slug) |
| --- | --- |
| `writing` | `marketing-copy`, `long-form`, `email-and-messaging`, `editing-and-grammar`, `translation` |
| `image-generation` | `text-to-image`, `image-editing`, `upscaling-and-restoration`, `product-photos` |
| `video-generation` | `text-to-video`, `avatar-video`, `video-editing-assist`, `short-form-clips` |
| `audio-voice` | `transcription`, `text-to-speech`, `music-generation`, `audio-cleanup`, `voice-cloning` |
| `coding-development` | `code-assistants`, `code-review-and-testing`, `app-builders`, `data-and-sql` |
| `research-knowledge` | `answer-engines`, `document-qa`, `literature-search`, `data-analysis` |
| `automation-agents` | `workflow-automation`, `ai-agents`, `browser-automation`, `chatbots-for-business` |
| `productivity` | `meeting-notes`, `note-taking`, `task-and-calendar`, `personal-assistants` |
| `business-marketing` | `seo-and-content`, `social-media`, `customer-support`, `sales-outreach`, `finance-and-ops` |
| `design` | `presentations`, `ui-ux`, `brand-and-logo`, `graphic-layout` |
| `education` | `tutoring`, `study-tools`, `course-creation`, `language-learning` |

## 3. Classification dimensions

| Dimension | Applies to | Cardinality | Values | Source of value |
| --- | --- | --- | --- | --- |
| Primary category | tool, workflow | exactly 1 | Section 1 | Editor |
| Subcategory | tool | 0-1 | Section 2 | Editor |
| Secondary categories | tool | 0-2 | Section 1 slugs | Editor |
| Use case | tool, workflow | 1-5 (tool `main_use_cases`), 1-3 tags | Tag namespace `use:` (section 6) | Editor, from product facts |
| Audience | tool, workflow, content | 1-4 | Section 7 | Editor |
| Difficulty | workflow | exactly 1 | Section 8 | Editor |
| Pricing class | tool | exactly 1 | Section 9 | Derived from `pricing_model` |
| Tool type | tool | exactly 1 | `product_type`, section 5 | Verified fact |
| Tags | tool, workflow | 0-8 | Section 6 | Editor |

## 4. Rules that prevent bad categories

| Rule | Statement | Test |
| --- | --- | --- |
| T-1 No duplicates | Two categories, subcategories or tags cannot have the same meaning. Compare labels and scope sentences | Reviewer checks 3 nearest existing values before approving a new one |
| T-2 No overlap | Every tool must be placeable by this test: "What is the user trying to do with the tool most often?" Answer decides the primary | Two reviewers (or editor on two separate days) must choose the same primary for a sample of 10 tools; see acceptance check TX-4 |
| T-3 Minimum population | A subcategory is created only when at least 3 tools (published or in review) would use it. A primary category needs at least 5 | Count query in [12](12-database-and-implementation-spec.md) section 9 |
| T-4 Not too broad | A value that would hold more than 40% of all tools must be split. Check at 50 and 100 tools | Distribution report |
| T-5 Not meaningless | No values such as "AI", "tools", "misc", "other", "general", "best", "new" | Banned word list on slug and label |
| T-6 Tasks not technologies | Use cases name a task ("transcribe-audio"), not a technology ("llm", "gpt") | Regex plus review |
| T-7 Vendor-neutral | Category labels never contain a product or company name | Review |
| T-8 Stable slugs | Slugs never change. A relabel keeps the slug. A retired value is marked `deprecated` and mapped to a replacement | Schema flag `is_deprecated` |
| T-9 Cardinality limits | Section 3 limits are hard constraints | DB check ([12](12-database-and-implementation-spec.md)) |
| T-10 Secondary only if real | A secondary category requires a `use:` tag from that category's domain | Validation in section 6 |

## 5. Tool type classification (`product_type`)

| Value | Meaning | Example (ILLUSTRATIVE) |
| --- | --- | --- |
| `WEB_APP` | Used in a browser | DraftPilot |
| `DESKTOP_APP` | Installed on Windows, macOS or Linux | n/a |
| `MOBILE_APP` | Installed on iOS or Android | n/a |
| `BROWSER_EXTENSION` | Browser add-on | n/a |
| `API_SERVICE` | Used through an API | n/a |
| `CLI_TOOL` | Command-line tool | LocalScribe |
| `MODEL_OR_LIBRARY` | Model weights or a code library | n/a |
| `PLUGIN_OR_INTEGRATION` | Add-on inside another product | n/a |
| `AGENT_PLATFORM` | Platform for building or running agents | n/a |

A tool with several access modes keeps the primary one in `product_type` and lists the rest in `supported_platforms`.

## 6. Tags

Format: `namespace:value`, lower-kebab-case, max 40 chars. Tags are rows in a `tag` table with `namespace`, `value`, `label`, `is_deprecated`.

| Namespace | Use | Cardinality per tool | Examples |
| --- | --- | --- | --- |
| `use:` | Task the tool performs. Maps to `main_use_cases.use_case_key` | 1-5 | `use:write-ad-copy`, `use:add-captions`, `use:transcribe-audio`, `use:create-presentation`, `use:summarise-meetings`, `use:generate-product-photos` |
| `feature:` | A verified capability | 0-4 | `feature:tone-control`, `feature:auto-transcription`, `feature:runs-locally`, `feature:team-sharing` |
| `workflow:` | Workflow-level tags | 0-3 | `workflow:content-repurposing`, `workflow:client-reporting` |

Rules: a `feature:` tag requires a `VERIFIED` claim for that feature. A `use:` tag requires that `main_use_cases` has the same key. Maximum 8 tags in total. No tags for brands, hype or pricing (pricing is a class, not a tag).

## 7. Audience classification

| Value | Phase 1 source | Definition |
| --- | --- | --- |
| `FREELANCER` | Primary segment | Sells services to clients alone or in a small team |
| `SOLOPRENEUR` | Primary segment | Runs a one-person business |
| `CREATOR` | Secondary segment | Publishes content (video, audio, writing, social) |
| `DEVELOPER` | Secondary segment | Independent developer building software |
| `GENERAL` | Added | Useful to most of the above with no specialist skill; used when none of the four is a better fit |

## 8. Difficulty levels (workflows)

| Value | Definition | Observable test |
| --- | --- | --- |
| `BEGINNER` | No technical skill, accounts only | Uses web apps only, no command line, no code, 6 steps or fewer |
| `INTERMEDIATE` | Comfortable installing an app, copy-pasting settings, or chaining 2-3 tools | Needs one install or one file transfer between tools, or 7-9 steps |
| `ADVANCED` | Needs a command line, API keys, scripting or self-hosting | Requires code, command line, API keys or more than 9 steps |

The highest level whose test is met sets the difficulty. WF-0001 in [03](03-workflow-data-model.md) uses a command-line tool, so it is `ADVANCED`.

## 9. Pricing classification

Derived from `pricing_model` in [02](02-tool-data-model.md); never entered by hand.

| Pricing class (bot filter) | Includes `pricing_model` | User meaning |
| --- | --- | --- |
| `FREE` | `FREE`, `OPEN_SOURCE_FREE` | No payment needed to use it as described (own hardware costs not counted) |
| `FREEMIUM` | `FREEMIUM` | Free plan exists; paid plans add limits or features |
| `TRIAL` | `FREE_TRIAL_THEN_PAID` | Free for a time, then paid |
| `PAID` | `PAID_SUBSCRIPTION`, `PAID_ONE_TIME`, `USAGE_BASED`, `OPEN_SOURCE_WITH_PAID_HOSTING` | Cost applies |
| `CONTACT` | `CONTACT_SALES` | Price not public |

## 10. Search, filter and recommendation support

| Bot capability | Fields used | Rule |
| --- | --- | --- |
| Browse by category | `primary_category`, `subcategory` | Shows only `PUBLISHED` tools. A tool also appears under its secondary categories with a "also in" marker |
| Search by task | `use:` tags, `main_use_cases.summary`, `name` | Task match ranks above name match |
| Filter | pricing class, audience, platform, open-source status, availability | Filters combine with AND within a field set, OR within a multi-value field |
| Sort | `latest_evaluation` overall score (when confidence is not `LOW`), `last_verified_at`, `name` | Sponsored status never changes sort (rule E-2 in [02](02-tool-data-model.md)) |
| Recommend | audience, use case, pricing class, workflow tool links | Recommends tools only with an approved evaluation; shows "Not yet rated" otherwise |
| Free-text search | `name`, `description`, tags | Plain PostgreSQL text search is enough for MVP ([12](12-database-and-implementation-spec.md)) |

## 11. Taxonomy change process

1. Anyone proposes a change in the `taxonomy_proposal` form: value, scope sentence, three existing tools it fits, three nearest existing values.
2. The Owner checks rules T-1 to T-10.
3. Approved changes are recorded as a short ADR if they add or remove a primary category, or as a changelog line in this file if they add a subcategory or tag.
4. Removal: set `is_deprecated = true`, map to a replacement, migrate tools, never reuse the slug.

## 12. Example classification (ILLUSTRATIVE)

| Tool | Primary | Subcategory | Secondary | Tags | Pricing class |
| --- | --- | --- | --- | --- | --- |
| QuickCaption | `video-generation` | `video-editing-assist` | `audio-voice` | `use:add-captions`, `feature:auto-transcription` | `FREE` |
| DraftPilot | `writing` | `marketing-copy` | `business-marketing` | `use:write-ad-copy`, `feature:tone-control` | `FREEMIUM` |
| SlideForge | `design` | `presentations` | `business-marketing` | `use:create-presentation` | `PAID` |
| LocalScribe | `audio-voice` | `transcription` | `productivity` | `use:transcribe-audio`, `feature:runs-locally` | `FREE` |

QuickCaption has primary `video-generation` although it only captions. Test T-2 (the user's most frequent task is working on video) puts it in video; the secondary `audio-voice` is allowed because T-10 is met by the `feature:auto-transcription` tag. A reviewer who thinks the tool is about speech recognition may move it. That is the kind of disagreement check TX-4 measures.
