# 15 Cost model

Confirmed costs: **none are confirmed**. No host, domain or paid service exists. Everything below is an estimate or a baseline from the owner's Phase 1 budget (about 5 to 10 USD per month, "no unnecessary paid subscriptions before validation").

| Item | Monthly estimate (USD) | Label | Notes |
| --- | --- | --- | --- |
| Telegram Bot API | 0 | Fact (Phase 1; free) | |
| Hosting (small VPS for bot, worker, dashboard behind TLS proxy) | 4 to 7 | Estimate, provider not chosen, price not checked in Phase 9 | OD-14 |
| Database | 0 | SQLite file today; ADR 0004 PostgreSQL would run on the same VPS | no managed DB |
| Storage and backups | 0 to 2 | Estimate | backup copy off the host needs a place, free tier possible |
| Domain | 0 | Not needed: Telegram-only. Only needed for a web terms page or dashboard TLS | decide if a public terms URL is required |
| TLS certificate | 0 | Free options exist (not verified here) | |
| LLM API | 0 | Cap default 0 (ADR 0008, Accepted). Manual research path works | any change needs the owner |
| Research infrastructure | 0 | Runs on the operator's machine | |
| Monitoring | 0 | Health check and log review by hand; a free uptime check is optional | |
| Other services | 0 | none | |
| **Total estimate** | **about 4 to 9** | Estimate | inside the 5 to 10 baseline if the VPS is at the low end |

Controls: the LLM cap stays 0. Any new paid service needs the owner's OK. Review the bill monthly. Unexpected-cost triggers: host price change, extra storage, any paid API key. Costs are separated from revenue in doc 11.
