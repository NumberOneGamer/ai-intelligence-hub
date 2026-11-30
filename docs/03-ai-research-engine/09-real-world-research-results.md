# 09 - Real-World Research Results

Status: Phase 3 draft v1.0 | Data: `research-engine/research-data/research.db` (not committed) + `research-data/tools/*.json` exports | Retrieval date: 2026-11-30

## 1. What was done

Thirteen real AI tools were researched on 2026-11-30 against 27 official sources (11 documentation pages, 5 legal or license pages, 11 pricing pages). Every page text captured is archived locally under `research-data/archive/` (gitignored; see section 8). Claims were entered as PROPOSED with quote-level evidence, per [04](04-claim-and-evidence-verification.md). No claim is VERIFIED: only a human reviewer can verify, and no human review has happened yet.

The pages were fetched with the platform's web fetch tool, not the engine's own fetcher. The engine fetcher was exercised separately (section 6). This matters for acceptance criterion R-4 and is stated plainly rather than smoothed over.

## 2. Tool set

| ID | Tool | Category | Pricing model | Open source | Claims | Tool status |
| --- | --- | --- | --- | --- | --- | --- |
| TL-0001 | ChatGPT | writing | FREEMIUM | no | 3 PROPOSED, 2 UNKNOWN | UNVERIFIED |
| TL-0002 | Claude | writing | FREEMIUM | no | 6 PROPOSED | UNVERIFIED |
| TL-0003 | ComfyUI | image-generation | OPEN_SOURCE_FREE | yes (GPL-3.0) | 4 PROPOSED | UNVERIFIED |
| TL-0004 | Leonardo.Ai | image-generation | FREEMIUM | no | 5 PROPOSED | UNVERIFIED |
| TL-0005 | Runway | video-generation | FREEMIUM | no | 4 PROPOSED | UNVERIFIED |
| TL-0006 | ElevenLabs | audio-voice | FREEMIUM | no | 4 PROPOSED | UNVERIFIED |
| TL-0007 | OpenAI Whisper | audio-voice | OPEN_SOURCE_FREE | yes (MIT) | 4 PROPOSED | UNVERIFIED |
| TL-0008 | Cursor | coding-development | FREEMIUM | UNKNOWN | 2 DISPUTED | DISPUTED |
| TL-0009 | Perplexity | research-knowledge | FREEMIUM | no | 2 PROPOSED, 1 UNKNOWN | UNVERIFIED |
| TL-0010 | n8n | automation-agents | OPEN_SOURCE_WITH_PAID_HOSTING | source-available | 3 PROPOSED | UNVERIFIED |
| TL-0011 | Zapier | automation-agents | FREEMIUM | no | 2 PROPOSED, 1 UNKNOWN | UNVERIFIED |
| TL-0012 | Notion | productivity | FREEMIUM | no | 3 PROPOSED | UNVERIFIED |
| TL-0013 | Gamma | business-marketing | FREEMIUM | no | 2 PROPOSED, 1 UNKNOWN | UNVERIFIED |

Spread check (Phase 3 brief section 7): 13 tools across 9 categories, mixing free open-source (ComfyUI, Whisper), source-available (n8n), and freemium proprietary products. No category has more than 2 tools. Categories `design` and `education` have no tool yet; they exist as allowed enum values under proposed ADR 0002 (temporary assumption, not owner-approved). Gamma is filed under business-marketing.

## 3. Sources

27 sources, all retrieved 2026-11-30 (UTC). Types per the Phase 2 source registry: OFFICIAL_DOCS 11, OFFICIAL_PRICING 11, OFFICIAL_LEGAL 5. Full URL list with per-source IDs (SRC-0001 to SRC-0027) is in the database and each JSON export. Every source row carries a SHA-256 content hash and an archive reference.

The shared-host rule S-2 (see [03](03-source-collection-spec.md)) applied to three license files served from raw.githubusercontent.com: they count as OFFICIAL_LEGAL only because the repository is the vendor's own official repository, and each claim names the repository path in its evidence.

## 4. Verification statistics

From `research-data/stats.py` against the committed-equivalent database, run 2026-11-30:

- Claims: 49 total. PROPOSED 42, UNKNOWN 5, DISPUTED 2, VERIFIED 0.
- Evidence excerpts: 62 across the 49 claims.
- Tools: 12 UNVERIFIED, 1 DISPUTED (Cursor). None REJECTED, none VERIFIED.
- Research sessions: 13, all mode AI_ASSISTED (the platform assistant read fetched text and proposed claims through `propose_claim`; no LLM API was called, see section 7).
- Audit events: 95. Verification events: 51 (state transitions and reviews recorded by the engine; none is a human verification).
- Confidence: Claude MEDIUM (two corroborating official sources on its main claims), all other tools LOW.

UNKNOWN claims are deliberate, not gaps to hide: ChatGPT, Zapier and Gamma serve JS-rendered pricing pages whose captured text contains no plan prices, and Perplexity's captured text showed only a US$167/month billed-annually top tier without a captured plan name. Per the brief, missing facts stay UNKNOWN rather than being guessed from memory.

## 5. What the quote rule caught

Seeding enforced the rule "every number in a statement must appear in a quoted excerpt." It rejected 5 of my own first-pass statements, which were then fixed by adding the exact quote:

1. Claude Free at $0 (quote added: "Try Claude $0 Free for everyone").
2. Claude Pro at $17 (quote added from the annual-billing line).
3. Runway Pro and Max plan prices (quotes added).
4. ElevenLabs Starter at $1 and Creator at $22 (quotes added).
5. Notion Free at $0 (quote added).

This is the mechanism working as designed: AI-drafted statements with plausible but unsourced numbers are refused until evidence is attached. Details in [08](08-test-strategy.md).

## 6. Engine fetcher live check

The engine's own SafeFetcher was run live on 2026-11-30 against three targets:

- `https://n8n.io/pricing/`: robots.txt read and respected, HTTP 200, 16,296 characters of text extracted, SHA-256 stored. This run also exposed and fixed a trailing-slash redirect loop bug.
- A deliberately wrong path on the same host: HTTP 404 recorded as a BROKEN source row, no crash.
- `http://127.0.0.1/`: refused before any network call (SSRF guard).

The engine fetcher and the platform fetcher returned slightly different text for the same pricing page (the engine's copy included "2.5K workflow executions" and "Start free trial" lines). Both are recorded; a human reviewer comparing them is exactly the intended workflow.

## 7. Cursor anomaly (DISPUTED)

On 2026-11-30, `cursor.com/pricing` and `docs.cursor.com` returned page text describing Grok and X (xAI) products rather than the Cursor code editor. Two explanations exist (a serving or rendering mix-up, or a real redirect/change) and the data cannot distinguish them. Per [04](04-claim-and-evidence-verification.md) both Cursor claims are DISPUTED, the tool is DISPUTED, and resolution needs a human to open the pages in a browser. Nothing about Cursor appears in any draft except as flagged.

## 8. Archive and copyright

Raw captured page texts (28 files) live in `research-data/archive/`, which is gitignored: republishing full vendor page copies in a public repo is a copyright risk. The committed record is the database exports (`tools/*.json`), which carry short quote excerpts, hashes, URLs and retrieval dates, enough for a reviewer to re-fetch and compare. Whether to keep the local archive at all, and for how long, is owner decision D-9, still open.

## 9. Practical workflow validation

Documented workflow (brief section 9): **turn an interview recording into a publishable draft package.**

- Audience: creators and freelancers who repurpose interviews.
- Steps: (1) record interview; (2) transcribe locally with OpenAI Whisper (open-source, MIT, runs free on own hardware); (3) summarize and draft posts from the transcript with Claude on its free plan; (4) optional: generate a voice-over with ElevenLabs free tier.
- Accounts needed: Claude account (free), ElevenLabs account (free tier). Whisper needs no account.
- Evidence: Whisper MIT license and local operation [TL-0007 claims, PROPOSED]; Claude free plan existence [CLM-000006 PROPOSED]; ElevenLabs free tier existence [TL-0006 claims, PROPOSED].

Status: **documented but NOT executed end to end.** No test recording was run; no account was created. Time and cost are estimates only: transcription cost is $0 plus own hardware time; Claude free plan has usage limits per its pricing page (PROPOSED claim); ElevenLabs free tier is restricted to non-commercial use per its terms as captured (PROPOSED claim, needs human verification before the workflow is recommended for commercial content). A draft of this workflow exists as `drafts/workflow_tutorial__openai-whisper.md`, status DRAFT_UNPUBLISHED.

## 10. Known gaps

- No VERIFIED claims: human review is the next step, and the CLI supports it (`verify --reviewer human:<name> --i-opened-the-source`, see [06](06-research-operations-guide.md)).
- Evaluations from [01](01-evaluation-test-protocols.md) are NOT PERFORMED: no tool accounts, no test inputs, no spending approval.
- JS-rendered pricing pages (ChatGPT, Zapier, Gamma) need a browser-capable fetch or manual capture; engine fetcher is plain HTTP.
- Key features, privacy notes and availability fields are missing for most tools (completeness 0.14 to 0.57); the fields exist and are marked missing rather than filled from memory.
