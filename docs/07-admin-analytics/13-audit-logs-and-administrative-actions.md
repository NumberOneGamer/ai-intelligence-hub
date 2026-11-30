# 13 Audit logs and administrative actions

`admin_audit` is append only (triggers block UPDATE and DELETE). Fields: UTC time, actor id and role, action, entity, result (OK, DENIED, REFUSED, FAILED), reason, redacted JSON detail. Passwords, tokens and card-like values are redacted before storage and in the viewer. The viewer (`/audit`, ADMIN and OWNER) merges dashboard audit with the Phase 5 billing audit and Phase 6 publication history, with filters. Login success and failure, CSRF rejection, denials, exports, role changes and every state change are recorded. Reads are not recorded.
