"""Publishing to the public and premium channels, without a server (Worker + D1 + cron).

Safety rules:
- A post's text is built ONLY from a tool the content layer lists as eligible (editorial APPROVED/PUBLISHED, VERIFIED claims). Eligibility is
  checked when the draft is made AND again at send time, so a withdrawn tool is never posted.
- Draft -> owner approval -> queue. Only the owner (numeric id) can draft, approve or unpublish.
- Sending is off unless PUB_ENABLED=true; a daily cap limits volume.
- Ambiguous send outcome (timeout/5xx) is stored as UNKNOWN and never retried (a retry could double-post).
- Every post keeps its channel and message id, so it can be listed and deleted."""
from .billing import audit_sql
from .telegram import TelegramError
from .timeutil import iso, utcnow, add_days
from . import fmt, taxonomy

CHANNELS = ("public", "premium")


class PubError(Exception):
    """Safe to show to the owner."""


def build_text(d):
    """The channel post body as Telegram HTML. Every value is escaped; only the tags in fmt.py are added.
    The facts and their wording are exactly the verified claim text; this function only lays it out."""
    from .content import PRICING_LABEL
    from . import fmt
    L = [fmt.b(d.card.name),
         fmt.i("%s | %s" % (taxonomy.label(d.card.category), PRICING_LABEL[d.card.pricing_model]))]
    if d.developer:
        L.append("By " + fmt.esc(d.developer))
    L += ["", fmt.esc(d.description)]
    if d.features:
        L += ["", fmt.b("Key features")] + ["• " + fmt.esc(x) for x in d.features[:5]]
    if d.pricing:
        L += ["", fmt.b("Pricing")] + ["• " + fmt.esc(x) for x in d.pricing[:3]]
    if d.free_plan:
        L += ["", fmt.b("Free plan")] + ["• " + fmt.esc(d.free_plan)]
    L += ["", fmt.quote("Facts from the official source, last verified %s. Prices change, so confirm on the official site."
                        % (d.card.last_verified or "")[:10]),
          "🔗 " + fmt.link(d.website),
          "🤖 More in the bot: @AI_lntelligence_Bot"]
    return fmt.truncate("\n".join(L), 3900)


class Publisher:
    def __init__(self, db, tg, cfg, content, clock=utcnow):
        self.db, self.tg, self.cfg, self.content, self.clock = db, tg, cfg, content, clock

    def _chat(self, key):
        chat = self.cfg.public_channel_id if key == "public" else self.cfg.channel_id
        if not chat:
            raise PubError("The %s channel is not configured." % key)
        return chat

    def _owner(self, actor):
        if self.cfg.owner_id is None or isinstance(actor, bool) or actor != self.cfg.owner_id:
            raise PermissionError("not authorised")

    async def preview(self, slug, key):
        """What would be posted. Nothing is sent or stored."""
        if key not in CHANNELS:
            raise PubError("Channel must be public or premium.")
        d = await self.content.tool_detail(slug)
        if d is None:
            raise PubError("'%s' is not eligible: it needs APPROVED/PUBLISHED status and verified claims. Nothing can be posted for it." % slug)
        return build_text(d)

    async def dry_run(self, actor, slug, key):
        self._owner(actor)
        text = await self.preview(slug, key)
        chat_ok = bool((self.cfg.public_channel_id if key == "public" else self.cfg.channel_id))
        from . import fmt
        head = ("👀 <b>DRY RUN</b> - nothing sent.\n"
                "Target: %s channel (%s). Sending enabled: %s. Daily cap: %s."
                % (fmt.esc(key), "configured" if chat_ok else "NOT configured",
                   "yes" if self.cfg.pub_enabled else "no", fmt.esc(self.cfg.pub_daily_cap)))
        return head + "\n\n" + text

    async def draft(self, actor, slug, key):
        self._owner(actor)
        text = await self.preview(slug, key)
        self._chat(key)
        now = self.clock()
        t = iso(now)
        try:
            res = await self.db.batch([("INSERT INTO pub_post(subject_slug,channel_key,body,status,created_by,created_at,updated_at) VALUES(?,?,?,'DRAFT',?,?,?)", (slug, key, text, actor, t, t)),
                                       audit_sql("ADMIN", actor, "PUB_DRAFT", "pub_post", slug, None, now, channel=key)])
        except Exception as e:
            if getattr(e, "constraint", False):
                raise PubError("A live post for '%s' in the %s channel already exists." % (slug, key)) from None
            raise
        pid = res[0].last_row_id or (await self.db.first("SELECT max(post_id) AS m FROM pub_post"))["m"]
        return pid, text

    async def approve(self, actor, post_id):
        self._owner(actor)
        now = self.clock()
        res = await self.db.batch([("UPDATE pub_post SET status='QUEUED', approved_by=?, approved_at=?, updated_at=? WHERE post_id=? AND status='DRAFT'", (actor, iso(now), iso(now), post_id)),
                                   audit_sql("ADMIN", actor, "PUB_APPROVED", "pub_post", post_id, None, now)])
        if not res[0].changes:
            raise PubError("Post %s is not a draft." % post_id)

    async def cancel(self, actor, post_id):
        self._owner(actor)
        res = await self.db.batch([("UPDATE pub_post SET status='CANCELLED', updated_at=? WHERE post_id=? AND status IN ('DRAFT','QUEUED')", (iso(self.clock()), post_id)),
                                   audit_sql("ADMIN", actor, "PUB_CANCELLED", "pub_post", post_id, None, self.clock())])
        if not res[0].changes:
            raise PubError("Post %s cannot be cancelled (already sending or sent)." % post_id)

    async def unpublish(self, actor, post_id):
        self._owner(actor)
        p = await self.db.first("SELECT * FROM pub_post WHERE post_id=?", (post_id,))
        if p is None or p["status"] != "PUBLISHED" or not p["message_id"]:
            raise PubError("Post %s is not a published post with a known message id." % post_id)
        try:
            await self.tg.delete_message(self._chat(p["channel_key"]), p["message_id"])
        except TelegramError as e:
            if e.code != 400:                           # 400 = already gone: treat as unpublished
                raise PubError("Telegram could not delete it (code %s). Still published." % e.code) from None
        now = self.clock()
        await self.db.batch([("UPDATE pub_post SET status='UNPUBLISHED', unpublished_at=?, updated_at=? WHERE post_id=? AND status='PUBLISHED'", (iso(now), iso(now), post_id)),
                             audit_sql("ADMIN", actor, "PUB_UNPUBLISHED", "pub_post", post_id, None, now, channel=p["channel_key"], message_id=p["message_id"])])

    async def log(self, limit=15):
        return await self.db.all("SELECT post_id, subject_slug, channel_key, status, message_id, published_at, last_error FROM pub_post ORDER BY post_id DESC LIMIT ?", (limit,))

    async def run_due(self):
        """Cron: send at most ONE approved post per run."""
        if not self.cfg.pub_enabled:
            return {"enabled": False}
        now = self.clock()
        since = iso(now - __import__("datetime").timedelta(hours=24))
        p = None
        for key in ("public", "premium"):               # the daily cap is per channel, so premium posts never use up the public cap
            sent = await self.db.value("SELECT count(*) FROM pub_post WHERE channel_key=? AND status IN ('PUBLISHED','UNPUBLISHED','UNKNOWN','SENDING') AND COALESCE(published_at, updated_at)>=?", (key, since))
            if sent >= self.cfg.pub_daily_cap:
                continue
            res = await self.db.query("UPDATE pub_post SET status='SENDING', updated_at=? WHERE post_id=(SELECT post_id FROM pub_post WHERE status='QUEUED' AND channel_key=? ORDER BY post_id LIMIT 1) AND status='QUEUED' RETURNING *", (iso(now), key))
            if res.rows:
                p = res.rows[0]
                break
        if p is None:
            return {"enabled": True, "sent": 0}
        if p["subject_slug"].startswith("doc-"):         # a written guide: the stored, reviewed body is sent as is
            text = p["body"]
            if not fmt.validate(text):
                await self._end(p, "FAILED", "stored guide is not valid Telegram HTML")
                return {"enabled": True, "failed": 1}
        else:
            d = await self.content.tool_detail(p["subject_slug"])
            if d is None:                                   # withdrawn or no longer verified since approval
                await self._end(p, "FAILED", "tool no longer eligible at send time")
                return {"enabled": True, "sent": 0, "failed": 1}
            text = build_text(d)
        try:
            chat = self._chat(p["channel_key"])
            msg = await self.tg.send_message(chat, text, parse_mode="HTML")
        except PubError as e:
            await self._end(p, "FAILED", str(e))
            return {"enabled": True, "failed": 1}
        except TelegramError as e:
            if e.transient:
                await self._end(p, "UNKNOWN", "outcome unknown (code %s); check the channel, not retried" % e.code)
                return {"enabled": True, "unknown": 1}
            await self._end(p, "FAILED", "telegram error %s" % e.code)
            return {"enabled": True, "failed": 1}
        mid = msg.get("message_id") if isinstance(msg, dict) else None
        t = iso(self.clock())
        await self.db.batch([("UPDATE pub_post SET status='PUBLISHED', message_id=?, published_at=?, body=?, updated_at=? WHERE post_id=? AND status='SENDING'", (mid, t, text, t, p["post_id"])),
                             audit_sql("SYSTEM", None, "PUB_PUBLISHED", "pub_post", p["post_id"], None, self.clock(), channel=p["channel_key"], message_id=mid)])
        return {"enabled": True, "sent": 1}

    async def _end(self, p, status, err):
        t = iso(self.clock())
        await self.db.batch([("UPDATE pub_post SET status=?, last_error=?, updated_at=? WHERE post_id=? AND status='SENDING'", (status, err[:300], t, p["post_id"])),
                             audit_sql("SYSTEM", None, "PUB_" + status, "pub_post", p["post_id"], None, self.clock(), error=err[:200])])
