"""Role-based access control. Enforced in AdminBackend (the service boundary), never only in templates.
Permission matrix (also rendered in docs/07-admin-analytics/03-role-based-access-control.md)."""

ROLES = ("OWNER", "ADMIN", "EDITOR", "VIEWER")

_ALL = {
    "overview.view", "overview.finance", "users.view", "memberships.view", "memberships.change",
    "payments.view", "payments.charge_id", "refunds.view", "refunds.review", "refunds.process",
    "content.view", "editorial.view", "editorial.edit", "editorial.approve", "publishing.view", "publishing.manage",
    "channels.view", "research.view", "analytics.view", "analytics.finance", "health.view", "alerts.manage",
    "audit.view", "settings.view", "settings.change", "admins.manage", "notes.add",
    "export.users", "export.memberships", "export.payments", "export.refunds", "export.publications",
    "export.content", "export.analytics", "export.audit",
}

PERMISSIONS = {
    "OWNER": frozenset(_ALL),
    "ADMIN": frozenset({
        "overview.view", "overview.finance", "users.view", "memberships.view", "memberships.change",
        "payments.view", "refunds.view", "refunds.review",
        "content.view", "editorial.view", "editorial.edit", "editorial.approve", "publishing.view", "publishing.manage",
        "channels.view", "research.view", "analytics.view", "analytics.finance", "health.view", "alerts.manage",
        "audit.view", "settings.view", "notes.add",
        "export.memberships", "export.publications", "export.content", "export.analytics"}),
    "EDITOR": frozenset({
        "overview.view", "content.view", "editorial.view", "editorial.edit",
        "publishing.view", "publishing.manage", "channels.view", "research.view", "analytics.view", "notes.add",
        "export.content", "export.publications"}),
    "VIEWER": frozenset({
        "overview.view", "content.view", "editorial.view", "publishing.view", "channels.view",
        "research.view", "analytics.view", "health.view"}),
}

# Operations that need a reason, an explicit confirmation flag and an audit event (brief 4.2).
HIGH_RISK = frozenset({"memberships.change", "refunds.review", "refunds.process", "admins.manage", "settings.change"})

assert all(p <= _ALL for p in PERMISSIONS.values())


def allowed(role, permission):
    return permission in PERMISSIONS.get(role, frozenset())


def matrix():
    perms = sorted(_ALL)
    return perms, {r: {p: p in PERMISSIONS[r] for p in perms} for r in ROLES}
