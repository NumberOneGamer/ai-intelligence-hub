# 06 - Research Operations Guide

Status: Phase 3 draft v1.0 | For: the owner as sole operator (ADR 0005, Proposed) | Code: `research-engine/aih/cli.py`

You never edit the database by hand. Every operation below is a command. Requirements: Python 3.10 or newer, no packages. Run from `research-engine/`.

```
export AIH_DB=research.db        # database file (default research.db)
export AIH_OPERATOR=sief         # your name in the audit log
python -m aih <command> ...
```

## 1. Commands

| Operation | Command | Result |
| --- | --- | --- |
| Add a candidate tool | `candidate-add "<name>" --url https://...` | Prints a discovery status: `NEW`, `DUPLICATE_SUSPECTED`, `NEEDS_HUMAN_REVIEW` or `REJECTED_UNSUPPORTED`, with the reason. Nothing is merged automatically. |
| Create the tool record | `tool-add record.json` | Validates fields against Phase 2 enums, creates `TL-xxxx` in `RESEARCHING`. Not verified. |
| Start research | `session-start TL-0001 [--ai]` | Prints a session id. Logs who and when. |
| Collect a source | `collect TL-0001 <url> --type OFFICIAL_PRICING --publisher "<vendor>"` | Safe fetch; stores text, hash, time. A failure is stored as a `BROKEN` or `INACCESSIBLE` source. A blocked URL prints an error. |
| Extract facts manually | `extract-manual <session> SRC-0001 items.json` | Creates `PROPOSED` claims. Each item needs `field_path`, `statement`, `value`, `quotes` (verbatim), or `"unknown": true`. |
| Extract with AI | `extract-ai <session> SRC-0001` | Needs provider variables (section 3). Without them it reports an error and nothing is written. |
| Inspect claims | `claims TL-0001 [--state PROPOSED]` and `claim-show CLM-000001` | Statement, evidence excerpts, source URLs and dates, state history. |
| Mark for manual verification | `mark-review CLM-000001 "<why>"` | Audit entry only. State stays `PROPOSED`. |
| Record a verification decision | `verify CLM-000001 --reviewer human:<name> --i-opened-the-source` or `dispute CLM-000001 "<note>"` | `verify` needs your attestation; sets expiry. |
| Research confidence | `confidence TL-0001` | Factors, missing fields, label (see [04](04-claim-and-evidence-verification.md) section 6). |
| Generate a draft | `draft TOOL_DISCOVERY TL-0001` (also `FULL_TOOL_REVIEW`, `TOOL_COMPARISON` with 2+ ids, `WORKFLOW_TUTORIAL`, `WEEKLY_DIGEST`, `PRODUCT_UPDATE`, `FREE_RESOURCE`, `PRICING_CHANGE_ALERT`, `PREMIUM_RECOMMENDATION`) | Prints Markdown. Stored as `DRAFT_UNPUBLISHED`. |
| Inspect history | `history TL-0001` | Sessions and audit events. |
| Export a tool record | `export TL-0001` | JSON with claims, evidence, sources, confidence. |
| Expire stale claims | `expire-sweep` | Moves overdue `VERIFIED` claims to `EXPIRED`. |

Exit code 2 means a validation or safety error with a plain message on stderr.

## 2. Standard research routine for one tool (about 30 to 60 minutes, estimate)

1. `candidate-add`. If not `NEW`, read the reason and decide yourself.
2. `tool-add` with the official site and category. Pick the primary category from Phase 2 doc 04. Phase 3 did this for 13 tools.
3. `session-start`.
4. `collect` the official pricing page, one docs page and the legal page (terms or licence). Check the source status in the output.
5. Extract claims (manual, or AI if configured). If a value is missing from the text, record an `UNKNOWN` claim; do not guess.
6. Open each source in a browser and verify or dispute each claim you can confirm. Verify prices within 30 days of use.
7. `confidence` to see what is still missing.
8. Only then `draft`. Read the "Missing facts" line.

## 3. Enabling AI extraction (optional)

```
export AIH_LLM_BASE_URL=https://<provider>/v1
export AIH_LLM_API_KEY=...          # never commit; put it in .env (ignored by git)
export AIH_LLM_MODEL=<model name>
export AIH_LLM_MAX_USD=1.00         # required spending cap
export AIH_LLM_PRICE_IN_PER_MTOK=... AIH_LLM_PRICE_OUT_PER_MTOK=...
```

Check the provider's own pricing page first and set a spending limit in their dashboard as well. Verify the real cost on the first runs. **Not exercised live in Phase 3.**

## 4. Reproducing the Phase 3 research data

```
python research-data/seed_phase3.py       # needs research-data/archive/ (local, not in git)
python research-data/make_drafts.py
python research-data/stats.py
python -m unittest discover -s tests
```

The archive is not committed (see [03](03-source-collection-spec.md) section 2). Without it, only the JSON exports under `research-data/tools/` and drafts under `research-data/drafts/` are available, and the real-data tests are skipped.

## 5. What this interface does not do

No scheduler, no web page, no bot, no publishing, no automatic re-verification. Pasting a quote that exists but does not support a statement is possible; the verification step is where that is caught.

## 6. Troubleshooting

| Message | Meaning |
| --- | --- |
| `IP literal hosts are not allowed` | URL uses an IP address. Use the vendor's domain name. |
| `resolves to non-public address` | DNS points to a private network. The fetch is refused. |
| `official source domain ... does not match` | The URL is not on the vendor's domain. Declare `official_domains` in the tool record only if it truly is the vendor's. |
| `quote not found in stored source text` | The quote is not literally in the stored page text. Copy from the stored text (`claim-show` or the source row). |
| `CL-2: reviewer must attest` | Add `--i-opened-the-source` after you opened it. |
