"""Runtime integration test against `pywrangler dev` (local workerd + local D1 + a local Telegram mock). No Cloudflare account, no network.
Usage: python3 integration/run_local.py   (expects dev server on :8787 and mock on :8991, see scripts/local_integration.sh)"""
import json, sqlite3, sys, time, urllib.request, urllib.error, glob

BASE, SECRET = "http://127.0.0.1:8787", "local-test-secret"
MOCK_LOG = sys.argv[1] if len(sys.argv) > 1 else "/tmp/mock_tg.log"
results = []


def post(path, body, secret=SECRET, method="POST"):
    data = json.dumps(body).encode() if body is not None else None
    h = {"content-type": "application/json"}
    if secret is not None:
        h["X-Telegram-Bot-Api-Secret-Token"] = secret
    req = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode(), (time.time() - t) * 1000
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(), (time.time() - t) * 1000


def check(name, cond, extra=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (" " + str(extra) if extra else ""))


def db():
    path = glob.glob(".wrangler/state/v3/d1/miniflare-D1DatabaseObject/*.sqlite")
    path = [p for p in path if "metadata" not in p][0]
    c = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    c.row_factory = sqlite3.Row
    return c


def mock_calls():
    try:
        return [json.loads(l) for l in open(MOCK_LOG)]
    except FileNotFoundError:
        return []


s, t, ms = post("/health", None, method="GET")
check("health ok, no secrets", s == 200 and "TOKEN" not in t and json.loads(t)["billing_ready"] is True, t)
check("GET /webhook -> 405", post("/webhook", None, method="GET")[0] == 405)
check("wrong secret -> 403", post("/webhook", {"update_id": 1}, secret="nope")[0] == 403)
check("missing secret -> 403", post("/webhook", {"update_id": 1}, secret=None)[0] == 403)
check("bad json -> 400", post("/webhook", {"update_id": "x"})[0] == 400)
check("unknown path -> 404", post("/other", {})[0] == 404)

uid = 424242
s, t, ms1 = post("/webhook", {"update_id": 1001, "message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": "/membership"}})
check("/membership -> 200", s == 200, (s, t, "%.0fms" % ms1))
c = db()
pay = c.execute("select * from billing_payment").fetchone()
check("pending payment stored", pay and pay["status"] == "PENDING" and pay["total_amount"] == 250, dict(pay) if pay else None)
inv = [x for x in mock_calls() if x["method"] == "sendInvoice"]
check("sendInvoice: XTR, empty provider token, one price", inv and inv[0]["body"]["currency"] == "XTR" and inv[0]["body"]["provider_token"] == "" and len(inv[0]["body"]["prices"]) == 1)
payload = pay["telegram_payment_payload"]

s, t, ms2 = post("/webhook", {"update_id": 1002, "pre_checkout_query": {"id": "pcq-1", "from": {"id": uid}, "currency": "XTR", "total_amount": 250, "invoice_payload": payload}})
ans = [x for x in mock_calls() if x["method"] == "answerPreCheckoutQuery"]
check("pre_checkout answered in same request, ok=true", s == 200 and ans and ans[-1]["body"]["ok"] is True, "%.0fms" % ms2)

s, t, _ = post("/webhook", {"update_id": 1003, "pre_checkout_query": {"id": "pcq-2", "from": {"id": uid}, "currency": "XTR", "total_amount": 1, "invoice_payload": payload}})
ans = [x for x in mock_calls() if x["method"] == "answerPreCheckoutQuery"]
check("pre_checkout wrong amount rejected", ans[-1]["body"]["ok"] is False)

sp = {"update_id": 1004, "message": {"message_id": 3, "from": {"id": uid}, "chat": {"id": uid, "type": "private"},
      "successful_payment": {"currency": "XTR", "total_amount": 250, "invoice_payload": payload, "telegram_payment_charge_id": "mock-charge-1"}}}
s, t, ms3 = post("/webhook", sp)
c = db()
m = c.execute("select * from billing_membership").fetchone()
check("successful_payment -> membership ACTIVE", s == 200 and m and m["status"] == "ACTIVE", (dict(m) if m else None, "%.0fms" % ms3))
exp1 = m["expires_at"]
s, t, _ = post("/webhook", sp)
check("same update_id again -> duplicate, no change", s == 200 and t == "duplicate")
sp2 = json.loads(json.dumps(sp)); sp2["update_id"] = 1005
s, t, _ = post("/webhook", sp2)
c = db()
check("same charge, new update_id -> no extra time", s == 200 and c.execute("select expires_at from billing_membership").fetchone()[0] == exp1)
check("exactly one PAID payment and one entitlement", c.execute("select count(*) from billing_payment where status='PAID'").fetchone()[0] == 1 and c.execute("select count(*) from billing_entitlement").fetchone()[0] == 1)
check("outbox has NOTIFY + PROVISION once each", sorted(r[0] for r in c.execute("select kind from billing_outbox")) == ["NOTIFY", "PROVISION"])

# cron: the scheduled handler must deliver the outbox
before = len(mock_calls())
req = urllib.request.Request("http://127.0.0.1:8787/cdn-cgi/handler/scheduled?cron=*/5+*+*+*+*", method="GET")
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        sc = r.status
except urllib.error.HTTPError as e:
    sc = e.code
time.sleep(1)
c = db()
jr = c.execute("select * from job_run order by run_id desc").fetchone()
check("scheduled handler ran, job_run ok", sc == 200 and jr and jr["ok"] == 1, (sc, dict(jr) if jr else None))
check("outbox delivered by cron", all(r[0] == "DONE" for r in c.execute("select status from billing_outbox")) and any(x["method"] == "createChatInviteLink" for x in mock_calls()[before:]))
print("\nSUMMARY: %d/%d passed" % (sum(1 for _, ok in results if ok), len(results)))
if jr:
    print("maintain summary:", jr["summary_json"])
sys.exit(0 if all(ok for _, ok in results) else 1)
