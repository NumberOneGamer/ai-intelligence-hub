# 03 Role-based access control

Roles: OWNER, ADMIN, EDITOR, VIEWER. Enforced in `Backend._need` (the service boundary), not in templates. Navigation hides pages a role cannot open, and the server still refuses direct URLs (403). Denials are audited (result DENIED).

High-risk operations (`admins.manage, memberships.change, refunds.process, refunds.review, settings.change`) need a reason of at least 5 characters and an explicit confirmation flag, and are audited as REFUSED when missing.

Decisions: editors and approvers follow the owner's answer D6-13 (editors = owner only for Telegram services). Editors in the dashboard can edit and submit but cannot approve; approval needs ADMIN or OWNER and an allowlisted linked Telegram id. This segregation is a Phase 7 design choice, NOT yet owner-approved.

Safeguards: an owner cannot change or disable their own role; the last owner cannot be demoted; role changes revoke the target's sessions and write `admin_role_history` (append only).

## Permission matrix (generated from `aihadmin/rbac.py`)
| Permission | OWNER | ADMIN | EDITOR | VIEWER |
| --- | --- | --- | --- | --- |
| `admins.manage` | yes | - | - | - |
| `alerts.manage` | yes | yes | - | - |
| `analytics.finance` | yes | yes | - | - |
| `analytics.view` | yes | yes | yes | yes |
| `audit.view` | yes | yes | - | - |
| `channels.view` | yes | yes | yes | yes |
| `content.view` | yes | yes | yes | yes |
| `editorial.approve` | yes | yes | - | - |
| `editorial.edit` | yes | yes | yes | - |
| `editorial.view` | yes | yes | yes | yes |
| `export.analytics` | yes | yes | - | - |
| `export.audit` | yes | - | - | - |
| `export.content` | yes | yes | yes | - |
| `export.memberships` | yes | yes | - | - |
| `export.payments` | yes | - | - | - |
| `export.publications` | yes | yes | yes | - |
| `export.refunds` | yes | - | - | - |
| `export.users` | yes | - | - | - |
| `health.view` | yes | yes | - | yes |
| `memberships.change` | yes | yes | - | - |
| `memberships.view` | yes | yes | - | - |
| `notes.add` | yes | yes | yes | - |
| `overview.finance` | yes | yes | - | - |
| `overview.view` | yes | yes | yes | yes |
| `payments.charge_id` | yes | - | - | - |
| `payments.view` | yes | yes | - | - |
| `publishing.manage` | yes | yes | yes | - |
| `publishing.view` | yes | yes | yes | yes |
| `refunds.process` | yes | - | - | - |
| `refunds.review` | yes | yes | - | - |
| `refunds.view` | yes | yes | - | - |
| `research.view` | yes | yes | yes | yes |
| `settings.change` | yes | - | - | - |
| `settings.view` | yes | yes | - | - |
| `users.view` | yes | yes | - | - |
