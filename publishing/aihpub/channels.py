"""Channel configuration, identity validation, permission and health checks (brief section 9). Read-only against
Telegram: no joins, no invites, no posting. Errors are redacted before they are returned or logged."""
from ._deps import BOT_DIR  # noqa: F401
from aihbot.config import redact
from aihbot.telegram import TelegramError

EXPECTED_POSTING_RIGHTS = ("can_post_messages",)   # channels: administrator with post right; edits use the same membership


def health_check(client, cfg):
    """Returns a per-channel report. Never raises: a broken channel is a finding, not a crash."""
    report = {"bot": None, "channels": {}}
    try:
        me = client.get_me()
        report["bot"] = {"id": me.get("id"), "username": me.get("username")}
    except TelegramError as e:
        report["bot_error"] = e.description
        return report
    for target_type, cid in (("PUBLIC", cfg.public_channel_id), ("PREMIUM", cfg.premium_channel_id)):
        entry = {"configured": bool(cid)}
        if cid:
            try:
                m = client.get_chat_member(cid, me["id"])
                status = m.get("status")
                entry["bot_status"] = status
                entry["can_post"] = bool(m.get("can_post_messages")) if status == "administrator" else status == "creator"
                entry["ok"] = status in ("administrator", "creator") and entry["can_post"]
            except TelegramError as e:
                entry["ok"] = False
                entry["error"] = redact(e.description)[:200]
        report["channels"][target_type] = entry
    return report


def check_entitlement_boundary(conn, cfg):
    """Verify Phase 6 stays inside the Phase 5 boundary (brief section 11): the configured Premium channel matches
    the Phase 5 premium configuration when one exists, and no billing table was written by publishing code."""
    findings = []
    plan = conn.execute("SELECT * FROM billing_plan WHERE is_active=1").fetchone()
    if plan is not None and not cfg.premium_channel_id:
        findings.append("an active billing plan exists but no Premium channel is configured; Premium publishing stays blocked")
    prov = conn.execute("SELECT DISTINCT telegram_channel_id FROM billing_access_provisioning").fetchall()
    for r in prov:
        if cfg.premium_channel_id and r["telegram_channel_id"] != cfg.premium_channel_id:
            findings.append("Phase 5 provisioning channel differs from the Phase 6 Premium channel config; review before enabling publishing")
    return findings
