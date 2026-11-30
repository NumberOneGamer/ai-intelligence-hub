"""WSGI presentation layer. Server-rendered HTML, no JavaScript, no external assets. It only calls Backend methods; it never
touches the database. Every output value is HTML-escaped. Security headers on every response; session cookie is HttpOnly,
SameSite=Strict and Secure (unless explicitly disabled for local http); every POST needs a per-session CSRF token."""
import hashlib, hmac, html, logging, secrets, time
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, urlencode, quote
from . import _deps  # noqa: F401
from . import rbac
from .auth import AuthError, RateLimited, csrf_token
from .backend import RefusedError
from .metrics import METRICS
from .analytics import PeriodError
from aihpub.states import PublishingError

log = logging.getLogger("aihadmin.web")
COOKIE = "aih_session"
MAX_BODY = 64 * 1024

NAV = [("Overview", "/", "overview.view"), ("Users", "/users", "users.view"), ("Memberships", "/memberships", "memberships.view"),
       ("Payments", "/payments", "payments.view"), ("Refunds", "/refunds", "refunds.view"), ("Content Library", "/content", "content.view"),
       ("Editorial Queue", "/editorial", "editorial.view"), ("Publishing", "/publishing", "publishing.view"), ("Channels", "/channels", "channels.view"),
       ("Research", "/research", "research.view"), ("Analytics", "/analytics", "analytics.view"), ("System Health", "/health", "health.view"),
       ("Audit Logs", "/audit", "audit.view"), ("Settings", "/settings", "settings.view")]

CSS = """:root{--bg:#101113;--s1:#18191c;--s2:#212328;--bd:#2d3036;--tx:#ececec;--mut:#9a9fa8;--ac:#d4a72c;--ok:#5cb85c;--warn:#e0a030;--bad:#d9534f}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 system-ui,Segoe UI,Roboto,sans-serif;display:flex;min-height:100vh}
nav{width:210px;background:var(--s1);border-right:1px solid var(--bd);padding:16px 0;flex:none}nav h1{font-size:14px;color:var(--ac);margin:0 16px 12px;letter-spacing:.04em}
nav a{display:block;padding:7px 16px;color:var(--mut);text-decoration:none}nav a:hover,nav a.on{color:var(--tx);background:var(--s2);border-left:2px solid var(--ac);padding-left:14px}
main{flex:1;padding:20px 26px;min-width:0}h2{margin:0 0 4px;font-size:20px}h3{margin:20px 0 8px;font-size:14px;color:var(--ac);text-transform:uppercase;letter-spacing:.05em}
.sub{color:var(--mut);margin-bottom:14px}.card{background:var(--s1);border:1px solid var(--bd);border-radius:6px;padding:12px 14px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px}.k{font-size:22px;font-weight:600}.kl{color:var(--mut);font-size:12px}
table{width:100%;border-collapse:collapse;background:var(--s1);border:1px solid var(--bd)}th,td{text-align:left;padding:6px 9px;border-bottom:1px solid var(--bd);font-size:13px;vertical-align:top}
th{background:var(--s2);color:var(--mut);font-weight:500}a{color:var(--ac)}.b{display:inline-block;padding:1px 7px;border-radius:9px;font-size:11px;background:var(--s2);border:1px solid var(--bd)}
.OK,.HEALTHY,.PUBLISHED,.PAID,.ACTIVE,.VERIFIED,.SENT{color:var(--ok)}.DEGRADED,.WARNING,.PENDING,.UNKNOWN,.PARTIAL,.PROPOSED,.NO_DATA{color:var(--warn)}
.DOWN,.CRITICAL,.FAILED,.DENIED,.REFUSED,.UNAVAILABLE,.REVIEW,.UNCERTAIN,.DISPUTED{color:var(--bad)}
.banner{border:1px solid var(--warn);color:var(--warn);padding:8px 12px;border-radius:6px;margin-bottom:12px}.err{border:1px solid var(--bad);color:var(--bad);padding:8px 12px;border-radius:6px;margin-bottom:12px}
.msg{border:1px solid var(--ok);color:var(--ok);padding:8px 12px;border-radius:6px;margin-bottom:12px}
input,select,textarea,button{background:var(--s2);color:var(--tx);border:1px solid var(--bd);border-radius:4px;padding:5px 8px;font:inherit}button{cursor:pointer;border-color:var(--ac);color:var(--ac)}
button[disabled]{opacity:.4;cursor:not-allowed;border-color:var(--bd);color:var(--mut)}form.inline{display:inline-flex;gap:6px;flex-wrap:wrap;align-items:center;margin:4px 0}
.bar{height:10px;background:var(--ac);border-radius:2px}.bw{background:var(--s2);border-radius:2px;width:220px}.pg{margin:8px 0}.note{color:var(--mut);font-size:12px}pre{white-space:pre-wrap;word-break:break-word}
@media(max-width:700px){body{flex-direction:column}nav{width:auto;display:flex;flex-wrap:wrap;padding:6px}nav h1{display:none}nav a{padding:6px 9px}}"""


def esc(v):
    return html.escape("" if v is None else str(v), quote=True)


def badge(v):
    s = esc(v)
    return f'<span class="b {s.split(":")[0].split(" ")[0]}">{s}</span>'


def q(**kw):
    return urlencode({k: v for k, v in kw.items() if v not in (None, "")})


class App:
    def __init__(self, backend, auth, cfg, bot_token_for_login=None, clock=time.time):
        self.b, self.auth, self.cfg = backend, auth, cfg
        self._login_secret = secrets.token_bytes(32)
        self._tg_token = bot_token_for_login if cfg.telegram_login_enabled else None
        self.clock = clock

    # ------------------------------------------------------------ plumbing
    def _login_token(self):
        ts = str(int(self.clock()))
        return ts + "." + hmac.new(self._login_secret, ts.encode(), hashlib.sha256).hexdigest()

    def _login_ok(self, tok):
        try:
            ts, mac = tok.split(".")
            return hmac.compare_digest(mac, hmac.new(self._login_secret, ts.encode(), hashlib.sha256).hexdigest()) and 0 <= self.clock() - int(ts) < 3600
        except Exception:
            return False

    def _headers(self, ctype="text/html; charset=utf-8", extra=()):
        h = [("Content-Type", ctype), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
             ("Referrer-Policy", "no-referrer"), ("Cross-Origin-Opener-Policy", "same-origin"),
             ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")]
        return h + list(extra)

    def _cookie(self, token, clear=False):
        c = f"{COOKIE}={'' if clear else token}; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if self.cfg.secure_cookies else "")
        return ("Set-Cookie", c + ("; Max-Age=0" if clear else f"; Max-Age={self.cfg.session_ttl_seconds}"))

    def __call__(self, environ, start_response):
        try:
            status, headers, body = self.handle(environ)
        except Exception:  # noqa: BLE001
            log.exception("unhandled error")
            status, headers, body = "500 Internal Server Error", self._headers(), self.page(None, "Error", '<div class="err">Something went wrong. It was logged.</div>', "")
        start_response(status, headers)
        return [body if isinstance(body, bytes) else body.encode("utf-8")]

    def handle(self, env):
        method, path = env["REQUEST_METHOD"], env.get("PATH_INFO", "/") or "/"
        qs = {k: v[0] for k, v in parse_qs(env.get("QUERY_STRING", ""), keep_blank_values=True).items()}
        form = {}
        if method == "POST":
            try:
                n = int(env.get("CONTENT_LENGTH") or 0)
            except ValueError:
                n = 0
            if n < 0:       # Phase 8 finding P8-F08: read(-1) would wait for the client to close the connection
                return "400 Bad Request", self._headers(), "bad request"
            if n > MAX_BODY:
                return "413 Payload Too Large", self._headers(), "too large"
            form = {k: v[0] for k, v in parse_qs(env["wsgi.input"].read(n).decode("utf-8", "replace"), keep_blank_values=True).items()}
        elif method not in ("GET", "HEAD"):
            return "405 Method Not Allowed", self._headers(), "method not allowed"
        ip = env.get("REMOTE_ADDR", "unknown")
        cookies = SimpleCookie(env.get("HTTP_COOKIE", ""))
        token = cookies[COOKIE].value if COOKIE in cookies else None
        if path == "/login":
            return self.login(method, form, ip)
        p = self.auth.authenticate(token)
        if p is None:
            return self.redirect("/login", extra=[self._cookie("", clear=True)] if token else [])
        try:
            if method == "POST":
                if not self.auth.check_csrf(p, form.get("csrf")):
                    self.b.c.execute("INSERT INTO admin_audit(ts,actor_admin_id,actor_role,action,entity_type,result,reason) VALUES(?,?,?,?,?,?,?)",
                                     (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), p.admin_id, p.role, "CSRF_REJECTED", "request", "DENIED", path[:60]))
                    return "403 Forbidden", self._headers(), self.page(p, "Forbidden", '<div class="err">Invalid or missing form token.</div>', path)
                if path == "/logout":
                    self.auth.logout(p)
                    return self.redirect("/login", extra=[self._cookie("", clear=True)])
                if path.startswith("/act/"):
                    return self.action(p, path[5:], form)
                return "404 Not Found", self._headers(), self.page(p, "Not found", "", path)
            return self.route(p, path, qs, qs.get("msg"), qs.get("err"))
        except PermissionError:
            return "403 Forbidden", self._headers(), self.page(p, "Forbidden", '<div class="err">You do not have permission for this.</div>', path)
        except LookupError as e:
            return "404 Not Found", self._headers(), self.page(p, "Not found", f'<div class="err">{esc(e)}</div>', path)
        except (ValueError, PeriodError, RefusedError, PublishingError) as e:
            return "400 Bad Request", self._headers(), self.page(p, "Request refused", f'<div class="err">{esc(e)}</div>', path)

    def redirect(self, to, extra=()):
        return "303 See Other", self._headers(extra=[("Location", to)] + list(extra)), b""

    def safe_next(self, nxt):
        return nxt if isinstance(nxt, str) and nxt.startswith("/") and not nxt.startswith("//") and "\\" not in nxt and len(nxt) < 300 else "/"

    # ------------------------------------------------------------ layout
    def page(self, p, title, content, path, msg=None, err=None, origin_banner=True):
        nav = ""
        if p is not None:
            links = "".join(f'<a href="{href}" class="{"on" if (path == href or (href != "/" and path.startswith(href))) else ""}">{label}</a>' for label, href, perm in NAV if rbac.allowed(p.role, perm))
            nav = (f'<nav><h1>AI INTELLIGENCE HUB</h1>{links}<form method="post" action="/logout" style="margin:14px 16px"><input type="hidden" name="csrf" value="{esc(csrf_token(p.csrf_secret, p.session_id))}">'
                   f'<div class="note">{esc(p.username)} ({esc(p.role)})</div><button>Log out</button></form></nav>')
        ban = ""
        if p is not None and origin_banner:
            o = self.b.origin()
            if o != "PRODUCTION":
                ban = f'<div class="banner">Data origin: <b>{esc(o)}</b>. This database is not confirmed production data. Money figures are NOT production revenue. No live Telegram Stars payment is verified.</div>'
            else:
                ban = '<div class="banner">Data origin: PRODUCTION (as declared by the owner). Stars figures are what Telegram reported to the bot; no live reconciliation with Telegram is performed here.</div>'
        flash = (f'<div class="msg">{esc(msg)}</div>' if msg else "") + (f'<div class="err">{esc(err)}</div>' if err else "")
        return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} - AIH Admin</title><style>{CSS}</style></head>'
                f'<body>{nav}<main>{ban}{flash}<h2>{esc(title)}</h2>{content}</main></body></html>')

    def csrf(self, p):
        return f'<input type="hidden" name="csrf" value="{esc(csrf_token(p.csrf_secret, p.session_id))}">'

    def table(self, rows, cols, links=None, empty="No records."):
        if not rows:
            return f'<div class="note">{esc(empty)}</div>'
        links = links or {}
        head = "".join(f"<th>{esc(c)}</th>" for c in cols)
        body = ""
        for r in rows:
            tds = ""
            for c in cols:
                v = r.get(c)
                cell = badge(v) if c in ("status", "result", "severity", "state", "membership_status", "entitlement_status", "job_status", "account_status") and v else esc(v)
                if c in links and v is not None:
                    cell = f'<a href="{esc(links[c](r))}">{esc(v)}</a>'
                tds += f"<td>{cell}</td>"
            body += f"<tr>{tds}</tr>"
        return f"<table><tr>{head}</tr>{body}</table>"

    def pager(self, res, path, params):
        if res["pages"] <= 1:
            return f'<div class="pg note">{res["total"]} record(s)</div>'
        prev = f'<a href="{path}?{q(**params, page=res["page"] - 1)}">prev</a>' if res["page"] > 1 else ""
        nxt = f'<a href="{path}?{q(**params, page=res["page"] + 1)}">next</a>' if res["page"] < res["pages"] else ""
        return f'<div class="pg note">{res["total"]} record(s), page {res["page"]} of {res["pages"]} {prev} {nxt}</div>'

    def metric_cards(self, ms):
        out = ""
        for m in ms:
            v = m["value"]
            if m["status"] != "OK" or isinstance(v, (list, dict)):
                body = badge(m["status"]) + (f'<div class="note">{esc(m["note"])}</div>' if m["note"] else "")
            elif m["unit"] == "ratio":
                body = f'<div class="k">{v * 100:.1f}%</div>'
            else:
                body = f'<div class="k">{esc(v)}{" Stars" if m["unit"] == "Stars" else ""}</div>'
            out += f'<div class="card"><div class="kl">{esc(m["label"])}</div>{body}<div class="note"><a href="/analytics#{esc(m["id"])}">definition</a></div></div>'
        return f'<div class="grid">{out}</div>'

    def bars(self, rows, label="label", n="n"):
        if not rows:
            return '<div class="note">No data.</div>'
        mx = max(r[n] for r in rows) or 1
        return "<table>" + "".join(f'<tr><td>{esc(r[label])}</td><td><div class="bw"><div class="bar" style="width:{int(100 * r[n] / mx)}%"></div></div></td><td>{esc(r[n])}</td></tr>' for r in rows) + "</table>"

    def form(self, p, action, fields, button, nxt, confirm=True, reason=True, disabled=False, hidden=None):
        f = self.csrf(p) + f'<input type="hidden" name="next" value="{esc(nxt)}">'
        for k, v in (hidden or {}).items():
            f += f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">'
        for name, ph in fields:
            f += f'<input name="{esc(name)}" placeholder="{esc(ph)}" required>'
        if reason:
            f += '<input name="reason" placeholder="reason (min 5 chars)" required minlength="5">'
        if confirm:
            f += '<label><input type="checkbox" name="confirm" value="1"> I confirm</label>'
        return f'<form class="inline" method="post" action="/act/{esc(action)}">{f}<button{" disabled" if disabled else ""}>{esc(button)}</button></form>'

    # ------------------------------------------------------------ login
    def login(self, method, form, ip):
        err = None
        if method == "POST":
            if not self._login_ok(form.get("lt", "")):
                err = "Form expired. Try again."
            else:
                try:
                    token, p = self.auth.login(form.get("username", ""), form.get("password", ""), ip)
                    return self.redirect("/", extra=[self._cookie(token)])
                except RateLimited as e:
                    err = str(e)
                except AuthError:
                    err = "Invalid credentials."
        body = (f'<div class="card" style="max-width:340px;margin:60px auto">{"<div class=err>" + esc(err) + "</div>" if err else ""}<form method="post" action="/login" style="display:grid;gap:8px">'
                f'<input type="hidden" name="lt" value="{esc(self._login_token())}"><input name="username" placeholder="username" autocomplete="username" required>'
                f'<input name="password" type="password" placeholder="password" autocomplete="current-password" required><button>Sign in</button></form></div>')
        return ("200 OK" if not err else "401 Unauthorized"), self._headers(), f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sign in</title><style>{CSS}</style></head><body><main><h2 style="text-align:center;color:var(--ac)">AI Intelligence Hub Admin</h2>{body}</main></body></html>'

    # ------------------------------------------------------------ routes
    def ok(self, p, title, content, path, msg=None, err=None):
        return "200 OK", self._headers(), self.page(p, title, content, path, msg, err)

    def route(self, p, path, qs, msg, err):
        b = self.b
        pg = qs.get("page", "1")
        pg = int(pg) if pg.isdigit() else 1
        if path == "/":
            return self.ok(p, "Overview", self.v_overview(p, b.overview(p, qs.get("since"), qs.get("until")), qs), path, msg, err)
        if path == "/users":
            r = b.users_list(p, qs.get("q"), pg)
            f = f'<form class="inline" method="get"><input name="q" value="{esc(qs.get("q"))}" placeholder="Telegram user id"><button>Search</button></form><div class="note">Usernames are not stored (data minimisation, ADR 0011).</div>'
            return self.ok(p, "Users", f + self.table(r["rows"], ["user_id", "first_seen_at", "last_seen_at", "account_status", "membership_status", "entitlement_status"], {"user_id": lambda x: f"/users/{x['user_id']}"}) + self.pager(r, "/users", {"q": qs.get("q")}), path, msg, err)
        if path.startswith("/users/") and path[7:].isdigit():
            return self.ok(p, f"User {path[7:]}", self.v_user(p, b.user_detail(p, int(path[7:]))), path, msg, err)
        if path == "/memberships":
            r = b.memberships_list(p, state=qs.get("state"), plan=qs.get("plan"), user_id=qs.get("user_id"), view=qs.get("view", "all"), page=pg,
                                   starts_from=qs.get("starts_from"), starts_to=qs.get("starts_to"), expires_from=qs.get("expires_from"), expires_to=qs.get("expires_to"))
            tabs = " ".join(f'<a href="/memberships?view={v}">{v}</a>' for v in ("all", "active", "expiring", "expired", "cancelled"))
            filt = ('<form class="inline" method="get"><input type="hidden" name="view" value="%s"><input name="state" placeholder="state" value="%s"><input name="plan" placeholder="plan" value="%s"><input name="user_id" placeholder="user id" value="%s">'
                    '<input name="expires_from" placeholder="expires from YYYY-MM-DD" value="%s"><input name="expires_to" placeholder="expires to" value="%s"><button>Filter</button></form>') % tuple(esc(x) for x in (qs.get("view", "all"), qs.get("state"), qs.get("plan"), qs.get("user_id"), qs.get("expires_from"), qs.get("expires_to")))
            return self.ok(p, "Memberships", f'<div class="sub">{tabs} (all times UTC)</div><div class="note">{esc(r["plan_status_note"])}</div>{filt}' +
                           self.table(r["rows"], ["membership_id", "user_id", "plan_id", "status", "source", "starts_at", "expires_at", "entitlement_status"], {"user_id": lambda x: f"/users/{x['user_id']}"}) +
                           self.pager(r, "/memberships", {k: qs.get(k) for k in ("view", "state", "plan", "user_id", "expires_from", "expires_to")}), path, msg, err)
        if path == "/payments":
            r = b.payments_list(p, qs.get("user_id"), qs.get("status"), qs.get("since"), qs.get("until"), qs.get("q"), pg)
            filt = ('<form class="inline" method="get"><input name="user_id" placeholder="Telegram user id" value="%s"><input name="status" placeholder="status" value="%s"><input name="q" placeholder="reference" value="%s">'
                    '<input name="since" placeholder="since YYYY-MM-DD" value="%s"><input name="until" placeholder="until" value="%s"><button>Filter</button></form>') % tuple(esc(qs.get(k)) for k in ("user_id", "status", "q", "since", "until"))
            return self.ok(p, "Payments", f'<div class="note">Stars (XTR) only. Pending invoices and REVIEW payments are not revenue. Origin: {esc(r["origin"])}.</div>{filt}' +
                           self.table(r["rows"], ["payment_id", "internal_reference", "user_id", "total_amount", "currency", "status", "classification", "created_at", "paid_at"], {"payment_id": lambda x: f"/payments/{x['payment_id']}"}) +
                           self.pager(r, "/payments", {k: qs.get(k) for k in ("user_id", "status", "q", "since", "until")}), path, msg, err)
        if path.startswith("/payments/") and path[10:].isdigit():
            return self.ok(p, f"Payment {path[10:]}", self.v_payment(p, b.payment_detail(p, int(path[10:])), path), path, msg, err)
        if path == "/refunds":
            r = b.refunds_list(p, qs.get("status"), pg)
            pol = r["processing"]
            return self.ok(p, "Refunds", f'<div class="banner">Refund policy: {esc(pol["policy"])}</div>' +
                           self.table(r["rows"], ["refund_id", "payment_id", "user_id", "total_amount", "status", "requested_at", "completed_at"], {"refund_id": lambda x: f"/refunds/{x['refund_id']}"}) + self.pager(r, "/refunds", {"status": qs.get("status")}), path, msg, err)
        if path.startswith("/refunds/") and path[9:].isdigit():
            return self.ok(p, f"Refund {path[9:]}", self.v_refund(p, b.refund_detail(p, int(path[9:])), path), path, msg, err)
        if path == "/content":
            r = b.tools_list(p, qs.get("q"), qs.get("category"), qs.get("verification"), qs.get("illustrative") == "1", qs.get("sort", "updated_at"), pg)
            f = (f'<form class="inline" method="get"><input name="q" placeholder="name" value="{esc(qs.get("q"))}"><input name="category" placeholder="category" value="{esc(qs.get("category"))}">'
                 f'<select name="verification"><option value="">any verification</option>' + "".join(f'<option{" selected" if qs.get("verification") == v else ""}>{v}</option>' for v in ("UNVERIFIED", "PARTIALLY_VERIFIED", "VERIFIED", "EXPIRED", "DISPUTED")) +
                 f'</select><select name="sort"><option>updated_at</option><option>name</option><option>category</option></select><label><input type="checkbox" name="illustrative" value="1"> show illustrative</label><button>Filter</button></form>')
            return self.ok(p, "Content Library", f + self.table(r["rows"], ["tool_id", "name", "primary_category", "research_status", "verification_status", "editorial_status", "verified_claims", "total_claims", "is_illustrative"], {"tool_id": lambda x: f"/content/tools/{x['tool_id']}"}, "No tool records. Nothing has been researched into this database yet.") +
                           self.pager(r, "/content", {k: qs.get(k) for k in ("q", "category", "verification", "sort", "illustrative")}), path, msg, err)
        if path.startswith("/content/tools/"):
            return self.ok(p, "Tool " + esc(path[15:]), self.v_tool(p, b.tool_detail(p, path[15:]), path), path, msg, err)
        if path == "/editorial":
            r = b.editorial_queue(p, qs.get("status"), qs.get("content_type"), qs.get("audience"), qs.get("since"), qs.get("until"), qs.get("scheduled_from"), qs.get("scheduled_to"), pg)
            head = (f'<div class="grid"><div class="card"><div class="kl">Claims awaiting verification</div><div class="k">{r["claims_needing_verification"]}</div></div>'
                    f'<div class="card"><div class="kl">Open corrections</div><div class="k">{r["open_corrections"]}</div></div></div><h3>By status</h3>' + self.bars(r["buckets"], "status") +
                    f'<div class="note">Editors: {esc(r["editors"])}</div><form class="inline" method="get"><input name="status" placeholder="status" value="{esc(qs.get("status"))}"><input name="content_type" placeholder="content type" value="{esc(qs.get("content_type"))}"><input name="audience" placeholder="PUBLIC/PREMIUM" value="{esc(qs.get("audience"))}"><button>Filter</button></form>')
            return self.ok(p, "Editorial Queue", head + self.table(r["rows"], ["publication_id", "content_type", "title", "audience", "content_version", "status", "approval_status", "created_by", "scheduled_at"], {"publication_id": lambda x: f"/publishing/{x['publication_id']}"}, "No content in the editorial workflow.") + self.pager(r, "/editorial", {k: qs.get(k) for k in ("status", "content_type", "audience")}), path, msg, err)
        if path == "/publishing":
            view = qs.get("view", "queue")
            r = b.publications_list(p, view, pg)
            tabs = " ".join(f'<a href="/publishing?view={v}">{v}</a>' for v in ("queue", "failed", "cancelled", "done", "history"))
            cols = ["publication_id", "content_type", "title", "audience", "status", "published_at"] if view == "history" else ["job_id", "publication_id", "title", "audience", "job_status", "attempts", "scheduled_at", "next_attempt_at", "last_error"]
            return self.ok(p, "Publishing", f'<div class="sub">{tabs} (UTC)</div>' + self.table(r["rows"], cols, {"publication_id": lambda x: f"/publishing/{x['publication_id']}"}) + self.pager(r, "/publishing", {"view": view}), path, msg, err)
        if path.startswith("/publishing/") and path[12:].isdigit():
            return self.ok(p, f"Publication {path[12:]}", self.v_pub(p, b.publication_detail(p, int(path[12:])), path), path, msg, err)
        if path == "/channels":
            return self.ok(p, "Channels", self.v_channels(b.channels_view(p, qs.get("since"), qs.get("until"))), path, msg, err)
        if path == "/research":
            r = b.research_view(p, qs.get("category"))
            bd = r["breakdowns"]
            return self.ok(p, "Research", f'<form class="inline" method="get"><input name="category" placeholder="category" value="{esc(qs.get("category"))}"><button>Filter</button></form>' + self.metric_cards(r["metrics"]) +
                           "<h3>Tools by category</h3>" + self.bars(bd["tools_by_category"]) + "<h3>Claims by state</h3>" + self.bars(bd["claims_by_state"]) + "<h3>Sources by type</h3>" + self.bars(bd["sources_by_type"]) +
                           '<div class="note">Zero verified claims is shown as zero. Research volume is not research quality. Illustrative (fixture) tools are excluded.</div>', path, msg, err)
        if path == "/analytics":
            return self.ok(p, "Analytics", self.v_analytics(p, b.analytics_view(p, qs.get("since"), qs.get("until")), qs), path, msg, err)
        if path == "/health":
            return self.ok(p, "System Health", self.v_health(p, b.health_view(p)), path, msg, err)
        if path == "/audit":
            r = b.audit_list(p, qs.get("source"), qs.get("actor"), qs.get("action"), qs.get("entity_type"), qs.get("result"), qs.get("since"), qs.get("until"), pg)
            f = ('<form class="inline" method="get"><select name="source"><option value="">all sources</option>' + "".join(f'<option{" selected" if qs.get("source") == s else ""}>{s}</option>' for s in ("dashboard", "billing", "publishing", "research")) +
                 f'</select><input name="actor" placeholder="actor" value="{esc(qs.get("actor"))}"><input name="action" placeholder="action" value="{esc(qs.get("action"))}"><input name="entity_type" placeholder="entity type" value="{esc(qs.get("entity_type"))}">'
                 f'<input name="result" placeholder="OK/DENIED/FAILED" value="{esc(qs.get("result"))}"><input name="since" placeholder="since YYYY-MM-DD" value="{esc(qs.get("since"))}"><input name="until" placeholder="until" value="{esc(qs.get("until"))}"><button>Filter</button></form>')
            return self.ok(p, "Audit Logs", '<div class="note">Read-only. Append-only at the database level. Sensitive keys are redacted. Times UTC.</div>' + f + self.table(r["rows"], ["ts", "source", "actor", "action", "entity_type", "entity_id", "result", "reason", "detail"]) +
                           self.pager(r, "/audit", {k: qs.get(k) for k in ("source", "actor", "action", "entity_type", "result", "since", "until")}), path, msg, err)
        if path == "/settings":
            return self.ok(p, "Settings", self.v_settings(p, b.settings_view(p)), path, msg, err)
        if path.startswith("/export/"):
            name, _, fmt = path[8:].partition(".")
            res = b.export(p, name, fmt or "csv", qs.get("since"), qs.get("until"))
            fname, ctype, data, trunc = res
            return "200 OK", self._headers(ctype, [("Content-Disposition", f'attachment; filename="{quote(fname)}"'), ("X-AIH-Timezone", "UTC"), ("X-AIH-Data-Origin", b.origin()), ("X-AIH-Truncated", str(bool(trunc)).lower())]), data
        return "404 Not Found", self._headers(), self.page(p, "Not found", "", path)

    # ------------------------------------------------------------ views
    def v_overview(self, p, d, qs):
        per = d["period"]
        out = (f'<div class="sub">Period (UTC): {esc(per["since_utc"])} to {esc(per["until_utc"])}</div><form class="inline" method="get"><input name="since" placeholder="since YYYY-MM-DD" value="{esc(qs.get("since"))}"><input name="until" placeholder="until" value="{esc(qs.get("until"))}"><button>Apply</button></form>')
        for title, key in (("Platform activity", "platform"), ("Membership", "membership"), ("Financial (Stars only)", "financial"), ("Content and editorial", "content")):
            if key in d:
                out += f"<h3>{title}</h3>" + self.metric_cards(d[key])
        if not d["financial_visible"]:
            out += '<div class="note">Financial figures are hidden for your role.</div>'
        out += "<h3>System</h3>"
        out += self.table([{"component": k, "status": v} for k, v in d["system"].items()], ["component", "status"]) if d["system"] else '<div class="note">Hidden for your role.</div>'
        out += "<h3>Recent dashboard activity</h3>" + self.table(d["recent_activity"], ["ts", "actor_role", "action", "entity_type", "entity_id", "result"], empty="No activity or not permitted.")
        return out

    def v_user(self, p, d):
        u = d["user"] or {}
        out = f'<div class="card"><b>Telegram ID</b> {esc(u.get("user_id", "-"))} | <b>Username</b> {esc(d["username"])} | <b>First seen</b> {esc(u.get("first_seen_at"))} | <b>Last seen</b> {esc(u.get("last_seen_at"))} | <b>Status</b> {badge(u.get("status", "-"))}</div>'
        if d["discrepancy"]:
            out += f'<div class="banner">Access discrepancy: {esc(d["discrepancy"])}</div>'
        out += "<h3>Membership and entitlement</h3>" + (self.table([d["membership"]], ["membership_id", "plan_id", "status", "source", "starts_at", "expires_at", "cancelled_at"]) if d["membership"] else '<div class="note">No membership.</div>')
        out += (self.table([d["entitlement"]], ["status", "granted_at", "expires_at", "revoked_at"]) if d["entitlement"] else "")
        out += "<h3>Premium channel access</h3>" + self.table(d["provisioning"], ["provisioning_id", "status", "invite_link_reference", "link_expires_at", "provisioned_at", "revoked_at", "last_error"], empty="No access records. Invite links are never shown.")
        if d["payments"] is not None:
            out += "<h3>Payments</h3>" + self.table(d["payments"], ["payment_id", "internal_reference", "total_amount", "status", "created_at", "paid_at"], {"payment_id": lambda x: f"/payments/{x['payment_id']}"})
        if d["refunds"] is not None:
            out += "<h3>Refunds</h3>" + self.table(d["refunds"], ["refund_id", "payment_id", "status", "requested_at", "completed_at"], {"refund_id": lambda x: f"/refunds/{x['refund_id']}"})
        uid = d["user"]["user_id"] if d["user"] else d["membership"]["user_id"]
        nxt = f"/users/{uid}"
        if rbac.allowed(p.role, "memberships.change"):
            out += "<h3>Manual membership actions (audited, confirm, reason)</h3>"
            out += self.form(p, "membership_grant", [("days", "days 1-366")], "Grant", nxt, hidden={"user_id": uid})
            out += self.form(p, "membership_suspend", [], "Suspend", nxt, hidden={"user_id": uid}) + self.form(p, "membership_reinstate", [], "Reinstate", nxt, hidden={"user_id": uid})
        out += "<h3>Support notes</h3>" + self.table(d["notes"], ["created_at", "author", "note"], empty="No notes.")
        if rbac.allowed(p.role, "notes.add"):
            out += self.form(p, "note_add", [("note", "internal note")], "Add note", nxt, confirm=False, reason=False, hidden={"entity_type": "user", "entity_id": uid})
        out += "<h3>Audit history</h3>" + self.table(d["audit"], ["ts", "actor_type", "actor_id", "event_type", "entity_type", "entity_id"], empty="No events.")
        return out

    def v_payment(self, p, d, path):
        out = f'<div class="card">{badge(d["status"])} {esc(d["classification"])} | Origin: {esc(d["origin"])}</div>' + self.table([{k: d[k] for k in ("internal_reference", "user_id", "plan_id", "currency", "total_amount", "received_currency", "received_amount", "payer_user_id", "telegram_charge_id", "precheckout_ok_at", "created_at", "expires_at", "paid_at")}],
                                                                                                                                    ["internal_reference", "user_id", "plan_id", "currency", "total_amount", "received_amount", "payer_user_id", "telegram_charge_id", "precheckout_ok_at", "created_at", "paid_at"])
        out += "<h3>Membership</h3>" + (self.table([d["membership"]], ["membership_id", "status", "starts_at", "expires_at", "source"]) if d["membership"] else '<div class="note">None.</div>')
        out += "<h3>Refunds</h3>" + self.table(d["refunds"], ["refund_id", "status", "requested_at", "completed_at", "last_error"], {"refund_id": lambda x: f"/refunds/{x['refund_id']}"}, "No refunds.")
        out += "<h3>Audit</h3>" + self.table(d["audit"], ["ts", "actor_type", "event_type"], empty="No events.")
        out += "<h3>Notes</h3>" + self.table(d["notes"], ["created_at", "author", "note"], empty="No notes.")
        if rbac.allowed(p.role, "notes.add"):
            out += self.form(p, "note_add", [("note", "internal note")], "Add note", path, confirm=False, reason=False, hidden={"entity_type": "payment", "entity_id": d["payment_id"]})
        return out

    def v_refund(self, p, d, path):
        out = f'<div class="card">{badge(d["status"])} payment {esc(d["payment_id"])} (user {esc(d["user_id"])}, {esc(d["total_amount"])} Stars) | requested by {esc(d["requested_by"])} | handled by {esc(d["processed_by"])}<br>Reason: {esc(d["reason"])}</div>'
        if d["ambiguous"]:
            out += '<div class="banner">OUTCOME UNRESOLVED: Telegram did not confirm. Reconcile with Telegram evidence. No blind retry. Not counted as completed.</div>'
        if d["last_error"]:
            out += f'<div class="err">Failure: {esc(d["last_error"])}</div>'
        out += f'<div class="banner">Refund policy: {esc(d["processing"]["policy"])}</div>'
        if rbac.allowed(p.role, "refunds.review") and d["status"] in ("REQUESTED", "UNDER_REVIEW", "APPROVED"):
            out += "<h3>Review (internal)</h3>"
            for step in ("start", "approve", "reject"):
                out += self.form(p, "refund_review", [], step.capitalize(), path, hidden={"refund_id": d["refund_id"], "step": step})
        if rbac.allowed(p.role, "refunds.process") and d["status"] == "APPROVED":
            out += "<h3>Process (OWNER only; calls Telegram)</h3>" + self.form(p, "refund_process", [], "Process refund", path, disabled=not d["processing"]["enabled"], hidden={"refund_id": d["refund_id"]})
        out += "<h3>Audit</h3>" + self.table(d["audit"], ["ts", "actor_type", "actor_id", "event_type"], empty="No events.")
        return out

    def v_tool(self, p, d, path):
        t = d["tool"]
        out = (f'<div class="card">{esc(t["name"])} | {esc(t["primary_category"])} | research {badge(t["research_status"])} | verification {badge(t["verification_status"])} | editorial {esc(t["editorial_status"])}'
               f'{" | <b>ILLUSTRATIVE (synthetic)</b>" if t["is_illustrative"] else ""}</div><div class="note">{esc(d["verification_actions"])}</div>')
        out += "<h3>Claims</h3>" + self.table(d["claims"], ["claim_id", "field_path", "statement", "state", "evidence_level", "evidence_count", "verified_by", "verified_at", "expires_at"], empty="No claims.")
        out += "<h3>Sources</h3>" + self.table(d["sources"], ["source_id", "source_type", "publisher", "url", "reliability", "verification_status", "accessed_at"], empty="No sources.")
        out += "<h3>Research sessions</h3>" + self.table(d["sessions"], ["session_id", "status", "mode", "operator", "started_at", "ended_at"], empty="None.")
        out += "<h3>Drafts</h3>" + self.table(d["drafts"], ["draft_id", "template", "version", "status", "authored_by", "created_at"], empty="None.")
        out += "<h3>Status history</h3>" + self.table(d["status_history"], ["at", "claim_id", "from_state", "to_state", "actor"], empty="None.")
        out += "<h3>Notes</h3>" + self.table(d["notes"], ["created_at", "author", "note"], empty="No notes.")
        if rbac.allowed(p.role, "notes.add"):
            out += self.form(p, "note_add", [("note", "internal note")], "Add note", path, confirm=False, reason=False, hidden={"entity_type": "tool", "entity_id": t["tool_id"]})
        return out

    def v_pub(self, p, d, path):
        out = (f'<div class="card"><b>{esc(d["title"])}</b> | {esc(d["content_type"])} | audience {esc(d["audience"] or "UNASSIGNED")} | version {esc(d["content_version"])} | {badge(d["status"])} approval {badge(d["approval_status"])}<br>'
               f'Result: <b>{esc(d["outcome"])}</b> | publishing switch: {"ON" if d["publishing_enabled"] else "OFF (nothing can be sent)"}</div>')
        out += "<h3>Per-channel result</h3>" + self.table(d["targets"], ["target_type", "status", "telegram_message_id", "attempts", "attempted_at", "published_at", "last_error"], empty="No targets yet.")
        out += "<h3>Approvals</h3>" + self.table(d["approvals"], ["approval_id", "reviewer_id", "approved_version", "audience", "status", "approved_at", "notes"], empty="None.")
        out += "<h3>Jobs</h3>" + self.table(d["jobs"], ["job_id", "status", "attempts", "max_attempts", "scheduled_at", "next_attempt_at", "last_error"], empty="None.")
        out += "<h3>Body</h3><pre>" + esc(d["body"]) + "</pre>"
        r, st = p.role, d["status"]
        if rbac.allowed(r, "editorial.edit") and st == "DRAFT_UNPUBLISHED":
            out += self.form(p, "pub_submit", [], "Submit for review", path, confirm=False, reason=False, hidden={"publication_id": d["publication_id"]})
        if rbac.allowed(r, "editorial.approve") and st == "EDITORIAL_REVIEW":
            out += self.form(p, "pub_approve", [], "Approve this version", path, reason=False, hidden={"publication_id": d["publication_id"]})
        if rbac.allowed(r, "editorial.approve") and st in ("APPROVED", "SCHEDULED", "QUEUED", "PUBLISH_FAILED"):
            out += self.form(p, "pub_revoke", [], "Revoke approval", path, hidden={"publication_id": d["publication_id"]})
        if rbac.allowed(r, "publishing.manage") and st == "APPROVED":
            out += self.form(p, "pub_schedule", [("when_utc", "UTC YYYY-MM-DDTHH:MM:SSZ")], "Schedule", path, reason=False, hidden={"publication_id": d["publication_id"]})
        if rbac.allowed(r, "publishing.manage") and st in ("SCHEDULED", "QUEUED", "PUBLISH_FAILED"):
            out += self.form(p, "pub_reschedule", [("when_utc", "UTC YYYY-MM-DDTHH:MM:SSZ")], "Reschedule", path, reason=False, hidden={"publication_id": d["publication_id"]})
        if rbac.allowed(r, "publishing.manage"):
            for j in d["jobs"]:
                if j["status"] == "QUEUED":
                    out += self.form(p, "pub_cancel_job", [], f"Cancel job {j['job_id']}", path, hidden={"job_id": j["job_id"]})
                if j["status"] == "FAILED":
                    out += self.form(p, "pub_retry_job", [], f"Retry job {j['job_id']}", path, reason=False, hidden={"job_id": j["job_id"]})
                if j["status"] == "UNCERTAIN":
                    out += f'<div class="banner">Job {esc(j["job_id"])} outcome UNCERTAIN: check the channel and reconcile with the publishing CLI. Retry is not offered.</div>'
        out += "<h3>History</h3>" + self.table(d["history"], ["ts", "actor_type", "actor_id", "event_type", "metadata_json"], empty="None.")
        out += "<h3>Notes</h3>" + self.table(d["notes"], ["created_at", "author", "note"], empty="No notes.")
        if rbac.allowed(r, "notes.add"):
            out += self.form(p, "note_add", [("note", "internal note")], "Add note", path, confirm=False, reason=False, hidden={"entity_type": "publication", "entity_id": d["publication_id"]})
        return out

    def v_channels(self, d):
        c = d["config"]
        out = '<div class="card">' + " | ".join(f"{esc(k)}: {esc(v)}" for k, v in c.items()) + "</div><div class=\"note\">Premium channel id is masked. Invite links are never shown.</div>"
        out += "<h3>Metrics</h3>" + self.metric_cards(d["metrics"][:2] + d["metrics"][3:])
        out += "<h3>Publication frequency (per UTC day)</h3>" + self.bars([{"label": r["day"], "n": r["n"]} for r in (d["metrics"][2]["value"] or [])])
        out += "<h3>Posts by audience and status</h3>" + self.table(d["distribution"], ["audience", "status", "n"]) + "<h3>Targets</h3>" + self.table(d["targets"], ["target_type", "status", "n"])
        out += '<div class="note">Subscriber counts, views, reach and click-through are UNAVAILABLE: not collected, and Telegram does not expose channel statistics to bots. Nothing is estimated.</div>'
        return out

    def v_analytics(self, p, d, qs):
        out = f'<div class="sub">Period (UTC): {esc(d["period"]["since_utc"])} to {esc(d["period"]["until_utc"])} | origin {esc(d["data_origin"])}</div><form class="inline" method="get"><input name="since" placeholder="since YYYY-MM-DD" value="{esc(qs.get("since"))}"><input name="until" placeholder="until" value="{esc(qs.get("until"))}"><button>Apply</button></form>'
        shown = set()
        for title, key in (("Platform", "platform"), ("Membership", "membership"), ("Financial (Stars)", "financial"), ("Business", "business"), ("Research", "research"), ("Content", "content"), ("Channels", "channels")):
            if key not in d:
                continue
            simple = [m for m in d[key] if not isinstance(m["value"], list) or m["status"] != "OK"]
            out += f"<h3>{title}</h3>" + self.metric_cards(simple)
            for m in d[key]:
                shown.add(m["id"])
                if isinstance(m["value"], list) and m["status"] == "OK":
                    out += f'<div class="card" id="v-{esc(m["id"])}"><b>{esc(m["label"])}</b>'
                    rows = m["value"]
                    out += self.table(rows, list(rows[0].keys()) if rows else []) + (f'<div class="note">{esc(m["note"])}</div>' if m["note"] else "") + "</div>"
        out += "<h3>Metric dictionary</h3>" + "".join(
            f'<div class="card" id="{esc(k)}"><b>{esc(m["name"])}</b> ({esc(k)})<br>Definition: {esc(m["definition"])}<br>Formula: {esc(m["formula"])}<br>Source: {esc(m["source"])} | Unit: {esc(m["unit"])} | Aggregation: {esc(m["aggregation"])} | Timezone: UTC<br>Exclusions: {esc(m["exclusions"])}<br>Limitations: {esc(m["limitations"])}</div>'
            for k, m in METRICS.items() if k in shown)
        out += '<h3>Exports</h3>' + " ".join(f'<a href="/export/{k}.csv">{k} CSV</a>' for k in self.b.EXPORTS if rbac.allowed(p.role, "export." + k))
        out += " " + ('<a href="/export/analytics.json">analytics JSON</a>' if rbac.allowed(p.role, "export.analytics") else "")
        return out

    def v_health(self, p, d):
        rows = [{"component": k, "status": v["status"], "detail": v["detail"], "last_ok": v["last_ok"], "last_error": v["last_error"], "errors": v["errors"], "checked": v["checked"], "depends_on": ", ".join(v.get("depends_on", []))} for k, v in d["components"].items()]
        out = self.table(rows, ["component", "status", "detail", "last_ok", "last_error", "errors", "checked", "depends_on"])
        out += '<div class="note">HEALTHY needs positive evidence. UNKNOWN means no evidence exists, not that it works. Workers do not write heartbeats yet.</div><h3>Alerts</h3>'
        out += self.table(d["alerts"], ["alert_id", "severity", "status", "alert_type", "detail", "occurrences", "first_seen_at", "last_seen_at"], empty="No open alerts.")
        if rbac.allowed(p.role, "alerts.manage"):
            for a in d["alerts"]:
                if a["status"] == "OPEN":
                    out += self.form(p, "alert_ack", [], f"Acknowledge {a['alert_id']}", "/health", confirm=False, reason=False, hidden={"alert_id": a["alert_id"]})
        out += "<h3>Failed jobs</h3>" + self.table(d["failed_jobs"]["publishing"], ["job_id", "publication_id", "status", "attempts", "last_error", "updated_at"], empty="No failed publishing jobs.")
        out += self.table(d["failed_jobs"]["outbox"], ["outbox_id", "kind", "status", "attempts", "last_error", "updated_at"], empty="No failed outbox items.")
        return out

    def v_settings(self, p, d):
        out = "<h3>Dashboard configuration (read-only, secrets never shown)</h3>" + self.table([{"key": k, "value": v} for k, v in d["dashboard"].items()], ["key", "value"])
        out += "<h3>Publishing configuration</h3>" + (self.table([{"key": k, "value": v} for k, v in d["publishing"].items()], ["key", "value"]) if d["publishing"] else '<div class="note">Not configured.</div>')
        out += f'<h3>Data origin</h3><div class="card">{esc(d["data_origin"])}</div>'
        if rbac.allowed(p.role, "settings.change"):
            out += '<form class="inline" method="post" action="/act/set_origin">' + self.csrf(p) + '<input type="hidden" name="next" value="/settings"><select name="origin">' + "".join(f"<option>{o}</option>" for o in d["data_origins"] if o != "UNSET") + '</select><input name="reason" placeholder="reason" required minlength="5"><label><input type="checkbox" name="confirm" value="1"> I confirm</label><button>Set data origin</button></form>'
        out += f'<h3>Refund processing</h3><div class="card">{esc(d["refund_processing"]["policy"])}</div>'
        if d["config_errors"]:
            out += "<h3>Configuration errors</h3>" + "".join(f'<div class="err">{esc(e)}</div>' for e in d["config_errors"])
        if d["admins"] is not None:
            out += "<h3>Administrators</h3>" + self.table(d["admins"], ["admin_id", "username", "role", "telegram_user_id", "status", "last_login_at"])
            out += self.form(p, "admin_create", [("username", "username"), ("role", "OWNER/ADMIN/EDITOR/VIEWER"), ("telegram_user_id", "Telegram id (optional ok)")], "Create administrator", "/settings")
            for a in d["admins"]:
                if a["admin_id"] != p.admin_id:
                    out += f'<div class="note">{esc(a["username"])}:</div>' + self.form(p, "admin_role", [("new_role", "role")], "Change role", "/settings", hidden={"admin_id": a["admin_id"]}) + \
                        self.form(p, "admin_status", [("status", "ACTIVE/DISABLED")], "Set status", "/settings", hidden={"admin_id": a["admin_id"]}) + self.form(p, "admin_reset", [], "Reset password", "/settings", hidden={"admin_id": a["admin_id"]})
        out += "<h3>Change history</h3>" + self.table(d["history"], ["ts", "actor_role", "action", "result", "reason"], empty="No changes.")
        return out

    # ------------------------------------------------------------ actions
    def action(self, p, name, f):
        b, nxt = self.b, self.safe_next(f.get("next"))
        confirm = f.get("confirm") == "1"
        reason = f.get("reason", "")
        def i(k):
            v = f.get(k, "")
            if not v.isdigit():
                raise ValueError(f"{k} must be a number")
            return int(v)
        msg = None
        shown_secret = None
        if name == "membership_grant":
            b.membership_grant(p, i("user_id"), i("days"), reason, confirm); msg = "Membership granted."
        elif name == "membership_suspend":
            b.membership_suspend(p, i("user_id"), reason, confirm); msg = "Membership suspended."
        elif name == "membership_reinstate":
            b.membership_reinstate(p, i("user_id"), reason, confirm); msg = "Membership reinstated."
        elif name == "refund_review":
            b.refund_review(p, i("refund_id"), f.get("step", ""), reason, confirm); msg = "Refund review step recorded."
        elif name == "refund_process":
            r = b.refund_process(p, i("refund_id"), reason, confirm); msg = "Refund processing requested. Status shown is what the backend recorded: " + str(r["status"])
        elif name == "pub_submit":
            b.pub_submit(p, i("publication_id")); msg = "Submitted for review."
        elif name == "pub_approve":
            b.pub_approve(p, i("publication_id"), reason, confirm); msg = "Approved (this version only)."
        elif name == "pub_revoke":
            b.pub_revoke(p, i("publication_id"), reason, confirm); msg = "Approval revoked."
        elif name == "pub_schedule":
            b.pub_schedule(p, i("publication_id"), f.get("when_utc", ""), confirm); msg = "Scheduled."
        elif name == "pub_reschedule":
            b.pub_reschedule(p, i("publication_id"), f.get("when_utc", ""), confirm); msg = "Rescheduled."
        elif name == "pub_cancel_job":
            b.pub_cancel_job(p, i("job_id"), reason, confirm); msg = "Job cancelled."
        elif name == "pub_retry_job":
            b.pub_retry_job(p, i("job_id"), confirm); msg = "Job re-queued."
        elif name == "note_add":
            b.add_note(p, f.get("entity_type", ""), f.get("entity_id", ""), f.get("note", "")); msg = "Note added."
        elif name == "alert_ack":
            b.alert_ack(p, i("alert_id")); msg = "Alert acknowledged."
        elif name == "set_origin":
            b.set_data_origin(p, f.get("origin", ""), reason, confirm); msg = "Data origin updated."
        elif name == "admin_create":
            tg = f.get("telegram_user_id", "")
            aid, pw = b.admin_create(p, f.get("username", ""), f.get("role", ""), int(tg) if tg.isdigit() else None, reason, confirm)
            shown_secret = ("Administrator created. Temporary password (shown once, not stored):", pw)
        elif name == "admin_role":
            b.admin_change_role(p, i("admin_id"), f.get("new_role", ""), reason, confirm); msg = "Role changed; the administrator's sessions were revoked."
        elif name == "admin_status":
            b.admin_set_status(p, i("admin_id"), f.get("status", ""), reason, confirm); msg = "Status changed."
        elif name == "admin_reset":
            shown_secret = ("Password reset. New temporary password (shown once, not stored):", b.admin_reset_password(p, i("admin_id"), reason, confirm))
        else:
            return "404 Not Found", self._headers(), self.page(p, "Not found", "", "/")
        if shown_secret:
            return "200 OK", self._headers(), self.page(p, "Done", f'<div class="msg">{esc(shown_secret[0])}</div><pre>{esc(shown_secret[1])}</pre><a href="{esc(nxt)}">Continue</a>', nxt)
        return self.redirect(nxt + ("&" if "?" in nxt else "?") + q(msg=msg))
