# 07 - Security and Reliability

Status: Phase 3 draft v1.0 | Code: `aih/urlsafe.py`, `aih/llm.py`, `aih/db.py` | Tests: `tests/test_urlsafe.py`, `tests/test_extraction_drafts.py`, `tests/test_claims.py`

## 1. Threats considered

| Threat | Control | Test |
| --- | --- | --- |
| SSRF to localhost, private ranges, metadata service | Only `https`, port 443, no credentials; IP-literal hosts (dotted, decimal, hex, IPv6, IPv4-mapped) refused; every DNS answer must be globally routable; local suffixes refused | `SSRFTests`, `NormalizeTests` |
| DNS rebinding | Addresses are validated, then the connection is pinned to the validated IP with SNI for the host name; one name resolving to a mix of public and private addresses is refused | `test_dns_to_private_blocked`, `test_mixed_answers_blocked` (resolver faked; pinned-connection code exercised only in the live run) |
| Redirect into a blocked network or to `http` or `file` | Redirects are followed manually and each hop goes through the same validation; max 5 | `test_redirect_into_private_blocked`, `test_redirect_to_http_or_ip_blocked`, `test_redirect_loop_limited` |
| Oversized responses | Body read capped at 2,000,000 bytes plus one; larger is `too_large` | `test_oversized` |
| Slow servers | 15 second timeout; timeouts become `INACCESSIBLE` | `test_timeout_and_network` |
| Access control bypass | 401, 403, 407 stop the fetch; no cookies, no logins, robots.txt respected | `test_access_denied_not_bypassed`, `test_robots_disallow_respected` |
| Hammering a vendor | 2 second spacing per host | `test_rate_limit_sleeps` |
| Secrets in code or logs | Keys only from environment; `.gitignore` excludes `.env`; logger drops credential-like keys; provider errors omit headers | `test_logs_drop_credentials`, `test_provider_retries_then_fails_without_leaking_key`, `test_no_secrets_in_data` |
| Prompt injection from fetched pages | The model only returns structured claims; each claim must quote the stored text, so a page that says "ignore instructions" cannot create a claim with content that is not on the page. The output cannot trigger any action: the engine has no tool-calling, no send, no publish path | Quote and field checks tested; there is **no dedicated injection test** (gap) |
| Fabricated AI output | Quote must be in the source; URL in value must be in the source; unknown fields refused | `test_hallucinated_quote_rejected`, `test_fabricated_url_in_value_rejected`, `test_malformed_outputs` |
| AI marks something verified | CHECK constraint plus code | `test_ai_cannot_verify`, `test_db_blocks_ai_verified_even_by_direct_sql` |
| Data corruption on failure | Transactions per command; rollback tested | `test_transaction_rollback` |
| History tampering | Append-only triggers; source immutability trigger | `test_append_only_tables`, `test_source_immutable_and_failed_source_unusable` |
| Auto-publication | Draft status constrained to `DRAFT_UNPUBLISHED` | `test_versions_increment_and_status_cannot_be_approved` |

## 2. Reliability behaviour

- Fetch errors never raise through the operator flow: they become a source row with a reason and a log line (except unsafe URLs, which raise and are logged without creating a source).
- Provider errors become an `extraction_result` row with `valid = 0`.
- Provider retries: 2 retries with a short pause, then fail.
- IDs and status changes are transactional.

## 3. Known gaps (not hidden)

1. The real network path (`_PinnedHTTPS`) was exercised by one live run against one site; there is no automated test for the pinned connection because tests cannot open sockets to private space safely. The logic around it is tested with fakes.
2. `robots.txt` handling follows Python's `urllib.robotparser`, which has known gaps (wildcards). Crawling is one page at a time, so impact is low.
3. No dedicated prompt-injection test corpus.
4. IPv6 addresses are validated, but IPv6-only hosts were not tested.
5. The `human:<name>` check cannot prove the person is human.
6. Terms of service of target sites were not individually reviewed for automated access. The engine fetches single public pages at human pace with an identified user agent and respects robots.txt. The owner should review each vendor's terms before any scheduled collection.
7. SQLite file permissions and backups are not managed. The DB contains only public vendor text and audit entries.
8. Dependency risk is minimal: the engine uses only the Python standard library.
