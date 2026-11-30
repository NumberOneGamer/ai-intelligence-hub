# 17 Testing and validation

Command: `cd admin-dashboard && python3 -m unittest discover -s tests`

| File | Tests |
| --- | --- |
| test_auth.py | 23 |
| test_rbac_users.py | 26 |
| test_finance.py | 20 |
| test_editorial_analytics_health.py | 32 |
| test_web_security_perf.py | 25 |
| Total new | 126, all OK |

Existing suites rerun on the same commit: telegram-bot 159 OK, publishing 81 OK, research-engine 84 OK (13 skipped, as before).

Covered: auth, sessions, rate limit, RBAC, high-risk gates, user and membership flows, Stars metrics, refunds, editorial and publishing through services, analytics definitions, health, alerts, audit append-only, exports, CSRF, XSS, SQL injection, open redirect, headers, and a 20,000 user, 10,000 payment synthetic dataset (page queries under 5 s, export under 3 s).

Not covered (NOT VERIFIED): real Telegram login, live Stars payments and refunds, browser rendering in a real browser (HTML checked by string only), concurrency under load, external penetration test, any deployment. Mocked or synthetic coverage is not production integration.
