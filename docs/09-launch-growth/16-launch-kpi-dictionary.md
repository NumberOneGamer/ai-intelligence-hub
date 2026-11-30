# 16 Launch KPI dictionary

Rules: real production data only. Test accounts, synthetic events and mocked payments never count (Phase 7 metrics carry a `data_origin` field; confirm it separates them before trusting any number). No target here is a prediction. "Source" says what exists today.

| Area | KPI | Definition and calculation | Data source today | Frequency | Limitations |
|---|---|---|---|---|---|
| Acquisition | Channel growth | Net subscribers per week | Telegram channel stats, read by hand | weekly | not collected by our system |
| Acquisition | Bot starts | Count of `bot_started` events | bot_event table | weekly | first /start only |
| Acquisition | Qualified visitors | Starts followed by one `tool_viewed` or `workflow_viewed` within 7 days | bot_event | weekly | per user_hash |
| Acquisition | Acquisition source | Starts by source label | **missing** (F-3) | weekly | cannot be measured yet |
| Activation | First useful interaction | Share of starters with tool or workflow view | bot_event | weekly | empty library gives 0 |
| Activation | First workflow viewed / first tool viewed | counts of those events per new user | bot_event | weekly | |
| Activation | Time to first value | Median time from `bot_started` to first view | bot_event ts | weekly | needs enough users |
| Conversion | Premium offer views | `premium_preview_opened` | bot_event | weekly | counts previews, not an offer screen |
| Conversion | Checkout starts | invoices created | **missing** until billing is wired | weekly | |
| Conversion | Successful payments | confirmed Star payments | billing store, not wired | weekly | must exclude test and refunded |
| Conversion | Visitor-to-paid | paid members / qualified visitors (same period) | combine | monthly | small numbers, wide uncertainty |
| Retention | Active memberships | memberships with expiry in the future | membership table (offline) | daily | |
| Retention | Renewal rate | members who bought again within 7 days of expiry / members expiring | membership | monthly | manual renewal |
| Retention | Cancellation rate | explicit cancellation requests / active | support log | monthly | cancel is not a state with manual renewal |
| Retention | Expiration rate | expired without renewal / expiring | membership | monthly | |
| Retention | Refund rate | refunded payments / payments | billing | monthly | |
| Retention | Member engagement | Members with at least one view or reaction in 14 days | not measurable for private channel content inside Telegram | monthly | Telegram does not give per-member reads |
| Content | Views, engagement, saves | Telegram channel post stats | by hand | weekly | |
| Content | Workflow usage | `workflow_viewed` | bot_event | weekly | |
| Content | Freshness | Share of published facts re-verified within 14 days | research db | weekly | |
| Content | Editorial correction rate | corrections / posts | correction log | monthly | |
| Financial | Gross payments | Stars received | billing | monthly | |
| Financial | Net proceeds | Stars x 0.013 less refunds less operating costs | billing and cost log | monthly | taxes excluded |
| Financial | Contribution margin | (reward after refunds) minus variable costs | same | monthly | variable cost is about 0 |

Vanity metrics (channel size, impressions) are never evidence that the business works. Paid members, renewals and refunds are.
