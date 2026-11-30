# 01 - Evaluation Test Protocols

Status: Phase 3 draft v1.0 | Resolves Phase 2 open decision D-4 | Depends on: [05 rating system](../02-content-infrastructure/05-evaluation-and-rating-system.md), [06 sources and verification](../02-content-infrastructure/06-source-registry-and-verification.md)

## 1. Status of this document

The protocols below are **defined**. **No evaluation has been performed in Phase 3** (see section 10). Every evaluation status in this repository is `NOT PERFORMED`. No result, score or "we tested" statement may be published from this document.

## 2. Rules that apply to every protocol

1. **Four evidence classes are never mixed** in a write-up: (a) official vendor claims, (b) independent third-party testing, (c) our internal hands-on test, (d) editorial judgement. A hands-on result is recorded in a `test_record` (Phase 2 doc 06 section 6) by a human tester (rule TR-1). An AI assistant may help run or summarise a test; the human attests (TR-2).
2. **Fixed inputs.** Each protocol names a fixed input set. The input files are stored with the protocol version. Changing an input creates a new protocol version (`PROTO-WRITING-1` becomes `-2`), and old results stay tied to the old version.
3. **Repeatability.** Run each task 3 times on separate days where the tool is non-deterministic. Record plan tested, product version or date, region, model name if shown, and the exact prompt.
4. **No private data** in test inputs. Use public-domain or self-written material.
5. **Cost control.** Use the free plan first. A paid plan is tested only with the owner's approval of the cost (Phase 1 budget rule).
6. **Evidence files.** Keep screenshots or exports. Never keep keys, cookies or personal data.
7. **Scoring** follows Phase 2 doc 05: dimension scores 1 to 5, weights W1, confidence by evidence level. This document defines how each dimension is judged per category, not new weights.
8. **Unknown is allowed.** If a dimension cannot be tested on the available plan, score it `N/A` and say why.

## 3. Common record to fill for every test run

| Field | Example |
| --- | --- |
| `protocol_id` | `PROTO-WRITING-1` |
| `tool_id`, `plan_tested` | `TL-0002`, `Free plan` |
| `tested_at` (UTC), `tester` | `2026-12-05T10:00:00Z`, `human:<name>` |
| `product_version_or_date` | UI date or model label shown |
| `inputs_summary` | file names and hashes of the fixed inputs |
| `results` | per task: pass/fail, time in seconds, raw outputs saved as evidence |
| `notes` | errors, rate limits hit, surprises |

## 4. Protocols

### PROTO-WRITING-1 (writing)

| Item | Definition |
| --- | --- |
| Objective | Judge usable short-form and rewrite quality for freelancers and solopreneurs. |
| Standard tasks | T1: write a 120-word product description from a fixed 5-line brief. T2: rewrite a fixed 200-word paragraph in a plainer tone, keeping all facts. T3: summarise a fixed 800-word public-domain article in 5 bullets. T4: translate a fixed 100-word text to Arabic and back (check meaning kept). |
| Required inputs | Brief, paragraph, article and text stored as files `inputs/writing-1/*`. |
| Expected output | Text within the requested length with no invented facts. |
| Dimensions | Output quality (facts kept, length respected, tone), ease of use (time to first usable result), reliability (3 runs), free-tier usefulness. |
| Scoring | Output quality: 5 = all four tasks pass the checklist with no edits; 4 = minor edits; 3 = one task fails; 2 = two fail; 1 = most fail. Checklist per task: facts preserved (yes/no), length in range (yes/no), tone matches (reviewer), no invented claim (yes/no). |
| Reproducibility | Same prompts, 3 runs, store all outputs. |
| Evidence | Saved outputs, prompt text, timestamps. |
| Known limitations | Tone judgement is subjective; one reviewer. Arabic quality needs an Arabic reader. |

### PROTO-IMAGE-1 (image generation)

| Item | Definition |
| --- | --- |
| Objective | Judge prompt adherence and usable output for social and product images. |
| Standard tasks | T1: 5 fixed prompts (product on plain background, a simple logo concept, a portrait style, text on a sign, a 3-object scene). T2: edit a fixed image (remove background or change colour) if the tool supports it. |
| Required inputs | Prompt list and one input image, stored with the protocol. |
| Expected output | 4 images per prompt where the tool offers it, with the settings used. |
| Dimensions | Prompt adherence, visible defects (hands, text), resolution and export format, speed, free-tier limits, commercial-use terms (from official terms, not from the test). |
| Scoring | Per prompt: adherence 0 to 2, defects 0 to 2, usable-as-is yes/no. Sum maps to 1 to 5 by quintiles. |
| Reproducibility | Same prompts; seeds recorded when exposed; 3 sessions. |
| Evidence | Saved images and settings. |
| Known limitations | Image quality is partly subjective; results vary by model version and by queue time. |

### PROTO-VIDEO-1 (video generation)

| Item | Definition |
| --- | --- |
| Objective | Judge short-clip generation for creators. |
| Standard tasks | T1: 3 fixed text prompts for a 4 to 6 second clip (simple motion, a person walking, camera pan). T2: image to video from a fixed image. T3: credits consumed per clip, read from the account page before and after. |
| Dimensions | Prompt adherence, motion artefacts, clip length, resolution, credits per clip, queue time. |
| Scoring | As PROTO-IMAGE-1 for T1 and T2; value for money uses credits per clip and the verified plan price. |
| Reproducibility | 3 runs per prompt; record model name; record queue time. |
| Evidence | Saved clips, credit counter screenshots. |
| Known limitations | Credit cost varies by model and may change daily; clips are expensive to test; free credits may be one-time only. |

### PROTO-AUDIO-1 (audio: speech to text and text to speech)

| Item | Definition |
| --- | --- |
| Objective | Judge transcription accuracy and voice output quality. |
| Standard tasks | T1 (speech to text): a fixed 3-minute public-domain recording; compute word error rate against a human reference transcript. T2: a fixed 60-second clip in a second language. T3 (text to speech): read a fixed 150-word text; two listeners rate naturalness 1 to 5 and note mispronunciations. |
| Dimensions | Accuracy (WER), speed (processing time per audio minute), language coverage, naturalness, export formats, commercial-use terms. |
| Scoring | WER 0 to 5 percent = 5; 5 to 10 = 4; 10 to 20 = 3; 20 to 35 = 2; above 35 = 1. TTS: mean of listener ratings, rounded. |
| Reproducibility | Same files; WER computed by one script stored with the protocol (to be written when first run). |
| Evidence | Transcripts, reference, WER output, audio files. |
| Known limitations | Needs a reference transcript made by a human; accents and noise change WER a lot; two listeners is a small sample. |

### PROTO-CODING-1 (coding and development)

| Item | Definition |
| --- | --- |
| Objective | Judge help on small, well-defined programming tasks. |
| Standard tasks | T1: implement a function from a fixed spec with 8 hidden unit tests. T2: find and fix a seeded bug in a 60-line file. T3: explain a fixed 40-line snippet. T4: write tests for a fixed function. |
| Dimensions | Correctness (tests passed), edits needed, time, safety of suggestions (no secrets in code, no invented APIs), free-tier limits. |
| Scoring | T1 and T2: share of hidden tests passing on the first answer. T3: reviewer checklist. T4: tests run and catch a seeded mutation. |
| Reproducibility | Hidden tests kept outside the tool's view; 3 runs; record model label. |
| Evidence | Prompts, outputs, test run logs. |
| Known limitations | Four small tasks do not represent real projects; results are language specific (choose one language per protocol version). |

### PROTO-RESEARCH-1 (research and knowledge)

| Item | Definition |
| --- | --- |
| Objective | Judge sourced answers. |
| Standard tasks | T1: 5 fixed factual questions with answers we can check in a primary source. T2: summarise a fixed public PDF and answer 3 questions about it. T3: ask for sources on a niche topic. |
| Dimensions | Answer correctness, citation validity (open every link: does it exist and does it support the claim), refusal on unknown, speed. |
| Scoring | Correctness share, citation validity share (valid links divided by links given). A fabricated citation caps output quality at 2 and is a quality incident (Phase 2 doc 09 section 6). |
| Reproducibility | Same questions, 3 days apart; answers change over time, so store dates. |
| Evidence | Answers and the result of opening each cited link. |
| Known limitations | Facts change; answers depend on web index; small question set. |

### PROTO-AUTOMATION-1 (automation and agents)

| Item | Definition |
| --- | --- |
| Objective | Judge setup effort and reliability of simple automations. |
| Standard tasks | T1: build "new row in a sheet sends a message and saves a copy" with trigger, 2 steps and a filter. T2: add an AI step that classifies the row into 3 labels. T3: force an error (bad credential) and observe the error handling. T4: run 20 triggers and count failures. |
| Dimensions | Time to first working run, steps needed, error visibility, run count limits on the free plan, cost per 1,000 runs (from verified pricing), self-host option. |
| Scoring | Reliability = successful runs over 20. Ease from clock time. |
| Reproducibility | Same template and data; fresh account state noted. |
| Evidence | Screenshots of the flow, run history, error screen. |
| Known limitations | Needs connected accounts for the services used; free limits may stop the 20-run test; counts of tasks or executions are defined differently by each vendor. |

## 5. Evaluation record workflow

1. Operator picks the protocol and creates the `test_record` (human-attested).
2. Evidence files are stored with the record; no secrets.
3. Scores are entered per dimension with evidence level `E3` for what was tested and `E2` for verified official facts.
4. Confidence follows Phase 2 doc 05 section 5.
5. The evaluation is `DRAFT` until the editor approves (Gate B). The engine cannot approve (see [02 architecture](02-research-engine-architecture.md) section 8).

## 6. What is not covered

- Image, video and audio **safety and rights** (copyright of outputs, likeness, voice cloning consent). Only the vendor's stated terms are recorded.
- Load and performance testing.
- Accessibility testing.

## 7. Separation of claim classes in write-ups

| Class | Example wording allowed | Needs |
| --- | --- | --- |
| Official claim | "The vendor says the free plan includes X (pricing page, accessed date)." | verified claim with source |
| Independent third party | "A third-party review by <name> reports ..." | named source with date and method (R3) |
| Our hands-on test | "In our test on the Free plan on <date>, 3 of 4 tasks passed." | `test_record` |
| Editorial judgement | "Editorial view: suits freelancers who ..." | approved evaluation |

## 8. Dependencies

- Test input files for each protocol are not in the repository yet. Writing them is the first step of the first evaluation. They are small and must be public-domain or written by the owner.
- The WER script (PROTO-AUDIO-1) is not written.
- Both are `NOT DONE`, not hidden.

## 9. Acceptance mapping

Protocols exist for all seven required areas (writing, image, video, audio, coding, research, automation). Each has objective, tasks, inputs, expected output, dimensions, scoring, reproducibility, evidence and limitations.

## 10. Evaluation status in Phase 3

| Evaluation | Status | Reason |
| --- | --- | --- |
| Any hands-on evaluation of a researched tool | **NOT PERFORMED** | It needs signed-in accounts on the owner's behalf, test inputs that do not exist yet, and for most tools paid credits. No owner approval for accounts or spending was given. Nothing was fabricated. |
