# Admin dashboard (Phase 7)

Server-rendered admin and analytics dashboard. Python 3.10 standard library only. Delivered for owner review; not deployed, not accepted.

```
python -m aihadmin init-db
python -m aihadmin create-owner --username NAME --telegram-id ID
python -m aihadmin check-config
python -m aihadmin serve          # loopback only by default
python -m aihadmin metric-dictionary
python3 -m unittest discover -s tests   # 126 tests, synthetic data only
```

See docs/07-admin-analytics/. Config template: dashboard.env.example (placeholders).
