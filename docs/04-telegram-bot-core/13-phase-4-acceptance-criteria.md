# 13 - Phase 4 Acceptance Criteria

Status: Phase 4 | Every row has an ID, description, result, evidence and test method. PASS only with execution evidence. "Mocked" means Telegram was simulated; the real service was not contacted.

## Mandatory

| ID | Criterion | Result | Evidence | Method |
| --- | --- | --- | --- | --- |
| AC-M1 | Bot initialises | PASS (mocked) | Runner.test_polling_offsets_commands_and_graceful_stop: getMe, setMyCommands, polling | automated |
| AC-M2 | Environment credentials work | PASS (mocked) | ConfigAndSecrets.test_missing_or_bad_token; `AIH_BOT_TOKEN= python3 -m aihbot run` exits 2 with a clear message | automated and manual |
| AC-M3 | Core commands work | PASS (mocked) | Commands.test_every_registered_command_responds (11 commands) | automated |
| AC-M4 | Onboarding works | PASS (mocked) | Commands.test_start_onboarding_creates_user_and_event | automated |
| AC-M5 | Navigation works (home, back, pagination, invalid and expired callbacks, repeats) | PASS (mocked) | Navigation (13 tests), EveryScreenIsWithinTelegramLimits walks 25+ screens | automated |
| AC-M6 | Search works | PASS on fixture data | Search (9 tests). No real tool is public, so real-content search is NOT VERIFIED | automated |
| AC-M7 | Category browsing works | PASS on fixture data | Eligibility.test_filters_and_pagination, Navigation.test_tool_flow_with_back | automated |
| AC-M8 | Tool profiles work for eligible records | PASS on fixture data | Navigation.test_tool_flow_with_back, Eligibility.test_tool_detail_has_no_internal_ids. Zero real eligible records exist | automated |
| AC-M9 | Workflow browsing works | PASS on fixture data | Navigation.test_workflow_labels_tested_vs_documented, test_hidden_workflows_not_reachable | automated |
| AC-M10 | Free resources work | PASS on fixture data | Navigation.test_free_resources_and_premium_preview | automated |
| AC-M11 | Premium previews work | PASS on fixture data | same test, plus premium workflow preview | automated |
| AC-M12 | Access restrictions enforced server-side | PASS | PremiumAccessEnforcedServerSide (4), Navigation.test_premium_forged_callback_cannot_unlock_steps | automated |
| AC-M13 | Preferences persist | PASS | Users.test_preferences_persist_and_validate, test_account_flow_through_bot | automated |
| AC-M14 | Support and policy commands work | PASS | Navigation.test_support_terms_help_texts; billing destination shown as placeholder | automated |
| AC-M15 | Research Engine integration works | PASS | Eligibility (builds through engine API), RealRecords (13 real records, 49 claims) | automated |
| AC-M16 | Unverified claims never presented as verified | PASS | Eligibility.test_proposed_disputed_unapproved_illustrative_never_listed, test_unverified_claim_state_is_not_shown, test_expired_claim_removes_tool, RealRecords | automated |
| AC-M17 | Empty states work | PASS | EmptyLibrary, RealRecords.test_search_and_bot_show_honest_empty_state | automated |
| AC-M18 | Error handling works | PASS (mocked) | Resilience (5), Client (8), Runner (4) | automated |
| AC-M19 | Security tests pass | PASS | CallbackGrammar forged data, hostile search input, oversized input, invalid user ids, secret redaction, repository token scan | automated |
| AC-M20 | Automated tests pass | PASS | 88 bot tests OK, 84 engine tests OK (13 skipped, archive absent) | automated |
| AC-M21 | Phase 1-3 functionality intact | PASS | Integrity.test_phase3_engine_tests_still_pass, test_no_phase3_files_modified_by_phase4; `git status` shows only new files plus README | automated |
| AC-M22 | No Phase 5 payment functionality | PASS | Integrity.test_no_payment_or_publishing_code scans the bot source | automated |
| AC-M23 | No Phase 6 publishing automation | PASS | same test; no channel posting method exists | automated |

## Advisory

| ID | Criterion | Result | Evidence | Method |
| --- | --- | --- | --- | --- |
| AC-A1 | Real Telegram deployment test | NOT VERIFIED | No bot token was available. Procedure in [11](11-testing-and-validation.md) section 5 | manual, not run |
| AC-A2 | Message rendering on real Telegram clients | NOT VERIFIED | Plain text design lowers risk; not seen on a device | manual, not run |
| AC-A3 | Real-content search quality | NOT VERIFIED | No public tools | needs approved content |
| AC-A4 | Load or concurrency behaviour | NOT VERIFIED | Single process by design, not load tested | not run |
| AC-A5 | Long polling over days (leaks, reconnects) | NOT VERIFIED | Only simulated | not run |
| AC-A6 | Webhook mode | NOT IMPLEMENTED | TA-4 | n/a |
| AC-A7 | Subcategory filtering | NOT IMPLEMENTED | Subcategories are parsed and shown on tool pages only | n/a |

## Completion statement

All 23 mandatory criteria pass, with the stated limits: Telegram mocked, tool, workflow, resource and preview behaviour shown on fixture data because no real record is publishable. Real Telegram testing is NOT VERIFIED, as the brief allows when no token is available.
