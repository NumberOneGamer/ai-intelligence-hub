# 03 - Source Collection Specification

Status: Phase 3 draft v1.0 | Implements: Phase 2 doc 06 sections 1, 2, 4 and 7 | Code: `aih/urlsafe.py`, `aih/sources.py`

## 1. Source priority

1. Official website. 2. Official docs. 3. Official pricing page. 4. Official changelog. 5. Official announcements. 6. Reputable independent sources. 7. Community feedback, supplementary only. These map to the Phase 2 source types (`OFFICIAL_WEBSITE`, `OFFICIAL_DOCS`, `OFFICIAL_PRICING`, `OFFICIAL_CHANGELOG`, `OFFICIAL_ANNOUNCEMENT`, `OFFICIAL_LEGAL`, `INDEPENDENT_REVIEW`, `COMMUNITY_FEEDBACK`). Which type can support which field is in `FIELD_ALLOWED_SOURCES` (`aih/enums.py`) and follows Phase 2 doc 06 section 4. The engine rejects, for example, a price claim backed by a review.

## 2. What is stored per source

URL (normalised) and final URL after redirects, source type, publisher, retrieval timestamp (UTC), HTTP status, reliability class, status (`CHECKED`, `BROKEN`, `INACCESSIBLE`, `UNCHECKED`, `OUTDATED`), SHA-256 of the content, the extracted text (local archive), and notes. A source row is never edited to point somewhere else (S-1); a changed page gets a new row.

**Storage of saved copies (Phase 2 open decision D-9).** The page text is kept in the local database and in `research-engine/research-data/archive/`, both ignored by git, because republishing vendor pages in a public repository is a copyright and size problem. The repository keeps the hashes and short verbatim excerpts. Consequence: someone without the archive can re-fetch the page but cannot prove the page had that text on that date. A durable private archive is still needed before the first `VERIFIED` pricing claim (rule S-3). This is a **deferred owner decision**.

## 3. Collection rules

| Rule | Implementation |
| --- | --- |
| Original URL preserved | `url` is the normalised input, `final_url` the last hop |
| Retrieval timestamp | `accessed_at` in UTC |
| Source type and publisher | Required; official types must be on the vendor's registrable domain, or a declared `official_domains` entry (S-2) |
| Shared hosts (github.com and similar) | A domain match proves nothing, so the URL must start with a declared `official_repo_prefixes` entry |
| Unavailable URL | Source row `BROKEN` (404, 410, 5xx, redirects) or `INACCESSIBLE` (timeout, network, DNS, 401, 403, robots, too large); no claims can use it |
| Redirects | Followed manually, up to 5, each hop re-validated |
| Duplicate sources | Same URL can be stored again as a new row when the page changed; the content hash shows whether it did |
| robots.txt | Fetched per host and respected. A 401 or 403 on robots.txt is treated as disallow. If robots.txt cannot be fetched, the engine proceeds and keeps pacing (documented choice) |
| Request limits | Minimum 2 seconds between requests to the same host; 15 second timeout; 2,000,000 byte body cap |
| No access bypass | No login, cookies, API keys or headless browser. A 401 or 403 stops the fetch. Pages that need a login or region are recorded `INACCESSIBLE` and need a human with legitimate access |
| No private content | Only public pages. HTTPS only. |
| Identification | `User-Agent: AIHubResearchBot/0.1 (+repo URL)` |

## 4. Manual sources

If a page cannot be fetched by the engine (JavaScript only, login, region), the operator can paste the text with `add_source(..., content_text=...)`. The note must say it was captured manually, with the date. The same quote rule applies: a claim quote must appear in the stored text.

## 5. Evidence excerpts

Each claim links to one or more `evidence` rows: a verbatim excerpt (3 to 1,200 characters) from a stored source. The engine refuses a claim whose quote is not found in the stored text (whitespace-normalised). This blocks invented quotes and numbers.

## 6. Extraction from fetched text

HTML is reduced to visible text. Anything rendered by JavaScript after load is not present. When a number is missing from the text, the correct record is an `UNKNOWN` claim saying so, not a guess. Real-world examples: ChatGPT, Zapier and Gamma pricing amounts did not appear in the text captured on 2026-11-30.

## 7. Live fetch check (executed)

On 2026-11-30 the engine's own fetcher was run against `https://n8n.io/pricing/`: robots.txt read, HTTP 200, HTML reduced to 16,296 characters of text, SHA-256 stored. A request to a non-existent page produced a `BROKEN` source row (`not_found`). A request to `https://127.0.0.1/...` was refused. The live run also found a bug (a trailing-slash redirect loop), now fixed and covered by a test. The 13 seeded tools were **not** fetched with this fetcher; they were fetched with the platform's web-fetch tool (see [09](09-real-world-research-results.md)).

The two fetchers returned different text for the same n8n page (the engine's version includes "2.5K workflow executions ... Start free trial"; the other did not). Different fetchers see different text, so each stored source is bound to its own hash.

## 8. Limits

- No crawling or discovery of unknown tools by search. Discovery accepts submitted names and URLs only.
- No JavaScript rendering.
- No scheduled re-collection. Re-collection is a manual command. The expiry sweep marks stale claims, but it does not re-fetch.
