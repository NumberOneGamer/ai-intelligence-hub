# 12 Integrations reference

Classification terms: LIVE (talked to a real service in normal operation), MOCKED (tested against fakes only), STUBBED, DISABLED, NOT IMPLEMENTED.

| Integration | Classification | Purpose and configuration | Limits |
| --- | --- | --- | --- |
| Telegram Bot API, free bot (`getUpdates`, `sendMessage`, `editMessageText`, `answerCallbackQuery`, `setMyCommands`, `getMe`) | MOCKED in tests; a partial manual run on a development bot was recorded in Phase 4 (not re-verified) | `AIH_BOT_TOKEN`, `https://api.telegram.org` | `sendMessage` retried only on 429 (P8-F02) |
| Telegram Stars payments (`sendInvoice`, `answerPreCheckoutQuery`, refund call) | MOCKED; client methods exist, **not wired** to `app.py`; startup refuses premium config | `AIH_PREMIUM_*` | L-01 to L-06 |
| Telegram channel posting and invite links (`createChatInviteLink`, `revokeChatInviteLink`, join request approve/decline, `getChatMember`, ban/unban) | MOCKED; publishing is DISABLED unless `AIH_PUB_ENABLED=true`; read-only `getChat`/`getChatMember` checks on the real channels were recorded on 2026-12-01 (doc 17 of Phase 6, not re-verified) | `AIH_PUB_*`, token | no real post was made |
| Telegram Login Widget for the dashboard | DISABLED (`AIHADM_TELEGRAM_LOGIN=false`), function not routed | | P8-F10 |
| LLM provider (OpenAI-compatible chat completions) | MOCKED (injected transport); never called live | `AIH_LLM_*`, https only | cap must be > 0 |
| Source page fetching (research `collect`) | REAL code path, exercised in Phase 3 manual research on 13 tools (recorded in Phase 3 report, not re-run) | URL safety checks (SSRF guards in `urlsafe.py`) | timeouts per socket op, no content-type allowlist (P8-F14) |
| Payment provider other than Stars | NOT IMPLEMENTED | | |
| Email, webhooks, CI/CD, monitoring, backups, error tracking | NOT IMPLEMENTED | | |
| Web hosting / deployment target | NOT IMPLEMENTED | OD-14 | |
