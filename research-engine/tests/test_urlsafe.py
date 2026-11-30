import unittest, socket
from helpers import *
from aih.urlsafe import *


def resolver_for(mapping):
    return lambda host: mapping[host]


def fake_transport(routes):
    def t(host, ip, path, headers, timeout, max_bytes):
        r = routes[(host, path)]
        if isinstance(r, Exception): raise r
        return r
    return t


class NormalizeTests(unittest.TestCase):
    def test_normalizes(self):
        self.assertEqual(normalize_url("HTTPS://Example.COM:443/Pricing/?utm_source=x&b=2&a=1#frag"), "https://example.com/Pricing/?a=1&b=2")
        self.assertEqual(normalize_url("https://example.com/pricing"), "https://example.com/pricing")
        self.assertEqual(normalize_url("https://example.com"), "https://example.com/")

    def test_rejects(self):
        for bad in ["http://example.com", "file:///etc/passwd", "ftp://example.com", "javascript:alert(1)", "https://user:pw@example.com/",
                    "https://example.com:8443/", "", "https:///nohost", "https://" + "a" * 3000 + ".com"]:
            with self.assertRaises(UnsafeURL, msg=bad): normalize_url(bad)

    def test_registrable_domain(self):
        self.assertEqual(registrable_domain("docs.n8n.io"), "n8n.io")
        self.assertEqual(registrable_domain("www.example.co.uk"), "example.co.uk")


class SSRFTests(unittest.TestCase):
    def check(self, url, mapping=None):
        return validate_target(url, resolver_for(mapping or {}))

    def test_ip_literals_blocked(self):
        for u in ["https://127.0.0.1/", "https://10.0.0.5/", "https://169.254.169.254/latest/meta-data/", "https://[::1]/", "https://2130706433/",
                  "https://0x7f000001/", "https://192.168.1.1/", "https://172.16.0.1/", "https://0.0.0.0/", "https://[::ffff:127.0.0.1]/"]:
            with self.assertRaises(UnsafeURL, msg=u): self.check(u)

    def test_local_hostnames_blocked(self):
        for u in ["https://localhost/", "https://app.localhost/", "https://printer.local/", "https://metadata.internal/"]:
            with self.assertRaises(UnsafeURL, msg=u): self.check(u)

    def test_dns_to_private_blocked(self):  # DNS rebinding style: public name resolving to private space
        for ip in ["127.0.0.1", "10.1.2.3", "169.254.169.254", "::1", "fd00::1", "100.64.0.1"]:
            with self.assertRaises(UnsafeURL, msg=ip): self.check("https://evil.example/", {"evil.example": [ip]})

    def test_mixed_answers_blocked(self):
        with self.assertRaises(UnsafeURL): self.check("https://evil.example/", {"evil.example": ["93.184.216.34", "10.0.0.1"]})

    def test_public_ok(self):
        n, host, ips = self.check("https://ok.example/p", {"ok.example": ["93.184.216.34"]})
        self.assertEqual(ips, ["93.184.216.34"])


class FetchTests(unittest.TestCase):
    R = {"ok.example": ["93.184.216.34"], "evil.example": ["93.184.216.35"], "priv.example": ["10.0.0.9"]}

    def fetcher(self, routes, **kw):
        routes = dict(routes); routes.setdefault(("ok.example", "/robots.txt"), (404, {}, b""))
        return SafeFetcher(resolver_for(self.R), fake_transport(routes), sleep=lambda s: None, min_delay=0, **kw)

    def test_fetch_ok(self):
        f = self.fetcher({("ok.example", "/pricing"): (200, {"content-type": "text/html"}, b"hello $5")}).fetch("https://ok.example/pricing")
        self.assertEqual(f["status"], 200); self.assertEqual(f["text"], "hello $5"); self.assertEqual(len(f["sha256"]), 64)

    def test_redirect_into_private_blocked(self):
        f = self.fetcher({("ok.example", "/a"): (302, {"location": "https://priv.example/secret"}, b"")})
        with self.assertRaises(UnsafeURL): f.fetch("https://ok.example/a")

    def test_redirect_to_http_or_ip_blocked(self):
        for loc in ["http://ok.example/x", "https://169.254.169.254/", "file:///etc/passwd"]:
            f = self.fetcher({("ok.example", "/a"): (301, {"location": loc}, b"")})
            with self.assertRaises(UnsafeURL, msg=loc): f.fetch("https://ok.example/a")

    def test_slash_redirect_is_followed_not_looped(self):  # found live against n8n.io: /pricing -> /pricing/
        f = self.fetcher({("ok.example", "/pricing"): (301, {"location": "/pricing/"}, b""), ("ok.example", "/pricing/"): (200, {}, b"ok")})
        r = f.fetch("https://ok.example/pricing"); self.assertEqual(r["text"], "ok"); self.assertEqual(r["final_url"], "https://ok.example/pricing/")

    def test_redirect_loop_limited(self):
        f = self.fetcher({("ok.example", "/a"): (302, {"location": "/a"}, b"")})
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/a")
        self.assertEqual(cm.exception.kind, "redirect")

    def test_html_converted_to_visible_text(self):
        f = self.fetcher({("ok.example", "/h"): (200, {"content-type": "text/html"}, b"<html><script>var x=1</script><h1>Pricing</h1><p>Pro $20/month</p><style>a{}</style></html>")})
        t = f.fetch("https://ok.example/h")["text"]; self.assertIn("Pro $20/month", t); self.assertNotIn("var x", t)

    def test_oversized(self):
        f = self.fetcher({("ok.example", "/big"): (200, {}, b"x" * 101)}, max_bytes=100)
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/big")
        self.assertEqual(cm.exception.kind, "too_large")

    def test_timeout_and_network(self):
        f = self.fetcher({("ok.example", "/t"): socket.timeout()})
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/t")
        self.assertEqual(cm.exception.kind, "timeout")
        f = self.fetcher({("ok.example", "/n"): ConnectionResetError()})
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/n")
        self.assertEqual(cm.exception.kind, "network")

    def test_access_denied_not_bypassed(self):
        f = self.fetcher({("ok.example", "/login"): (403, {}, b"no")})
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/login")
        self.assertEqual(cm.exception.kind, "access_denied")

    def test_robots_disallow_respected(self):
        f = self.fetcher({("ok.example", "/robots.txt"): (200, {}, b"User-agent: *\nDisallow: /private\n"), ("ok.example", "/private/x"): (200, {}, b"secret")})
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/private/x")
        self.assertEqual(cm.exception.kind, "robots")

    def test_rate_limit_sleeps(self):
        slept = []; t = [0.0]
        f = SafeFetcher(resolver_for(self.R), fake_transport({("ok.example", "/robots.txt"): (404, {}, b""), ("ok.example", "/1"): (200, {}, b"a"), ("ok.example", "/2"): (200, {}, b"b")}),
                        sleep=lambda s: slept.append(s), clock=lambda: t[0], min_delay=2.0)
        f.fetch("https://ok.example/1"); f.fetch("https://ok.example/2")
        self.assertTrue(slept and max(slept) > 0)

    def test_http_500_and_404(self):
        f = self.fetcher({("ok.example", "/e"): (500, {}, b""), ("ok.example", "/m"): (404, {}, b"")})
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/e")
        self.assertEqual(cm.exception.kind, "http_error")
        with self.assertRaises(FetchError) as cm: f.fetch("https://ok.example/m")
        self.assertEqual(cm.exception.kind, "not_found")

    def test_collect_records_failure_as_source_row(self):
        c = connect(); tid = make_tool(c)
        f = self.fetcher({("demotool.dev", "/pricing"): (404, {}, b"")})
        f.resolver = resolver_for({**self.R, "demotool.dev": ["93.184.216.40"]}); f.transport = fake_transport({("demotool.dev", "/robots.txt"): (404, {}, b""), ("demotool.dev", "/pricing"): (404, {}, b"")})
        sid = sources.collect(c, tid, "https://demotool.dev/pricing", "OFFICIAL_PRICING", "Demo Inc", f)
        self.assertEqual(c.execute("SELECT verification_status FROM source WHERE source_id=?", (sid,)).fetchone()[0], "BROKEN")

    def test_collect_blocked_url_raises_and_logs(self):
        c = connect(); tid = make_tool(c)
        with self.assertRaises(UnsafeURL): sources.collect(c, tid, "https://127.0.0.1/pricing", "OFFICIAL_PRICING", "Demo Inc", self.fetcher({}))
        self.assertEqual(c.execute("SELECT count(*) FROM research_log WHERE event='source.blocked_url'").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
