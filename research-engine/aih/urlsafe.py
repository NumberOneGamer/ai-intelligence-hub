"""URL normalisation, SSRF protection and a safe HTTPS fetcher.

Rules: https only, port 443 only, no credentials in the URL, every resolved address must be
globally routable, redirects are followed manually and re-validated, the connection is pinned to
the validated IP (blocks DNS rebinding), body size and time are capped, robots.txt is respected,
and requests to one host are spaced out. No authentication is ever sent."""
import ipaddress, socket, ssl, time, http.client, urllib.parse, urllib.robotparser, hashlib, re

USER_AGENT = "AIHubResearchBot/0.1 (+https://github.com/NumberOneGamer/ai-intelligence-hub; contact: repo owner)"
MAX_BYTES = 2_000_000
TIMEOUT_S = 15
MAX_REDIRECTS = 5
MIN_DELAY_S = 2.0
TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
                   "gclid", "fbclid", "ref", "mc_cid", "mc_eid"}


from html.parser import HTMLParser


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg"}
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP: self.skip += 1
        elif tag in {"br", "p", "div", "li", "tr", "h1", "h2", "h3", "h4", "section"}: self.out.append("\n")
    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip: self.skip -= 1
    def handle_data(self, d):
        if not self.skip and d.strip(): self.out.append(d.strip() + " ")


def html_to_text(html: str) -> str:
    """Visible text only (scripts/styles dropped). Client-rendered values will be absent: that is a known limit."""
    p = _Text(); p.feed(html)
    return re.sub(r"\n\s*\n+", "\n", "".join(p.out)).strip()


class UnsafeURL(ValueError):
    pass


class FetchError(Exception):
    def __init__(self, kind, msg=""):
        super().__init__(f"{kind}: {msg}")
        self.kind = kind


def normalize_url(url: str) -> str:
    """Lowercase scheme/host, drop default port, fragment and tracking params; keep the path as given."""
    if not isinstance(url, str) or not url.strip() or len(url) > 2048:
        raise UnsafeURL("empty or too long")
    u = urllib.parse.urlsplit(url.strip())
    if u.scheme.lower() != "https":
        raise UnsafeURL(f"scheme not allowed: {u.scheme or 'none'}")
    if u.username or u.password:
        raise UnsafeURL("credentials in URL")
    host = (u.hostname or "").lower().rstrip(".")
    if not host:
        raise UnsafeURL("no host")
    if _looks_like_ip_literal(host):
        raise UnsafeURL("IP literal hosts are not allowed")
    try:
        port = u.port
    except ValueError:
        raise UnsafeURL("bad port")
    if port not in (None, 443):
        raise UnsafeURL("port not allowed")
    q = urllib.parse.parse_qsl(u.query, keep_blank_values=True)
    q = sorted((k, v) for k, v in q if k.lower() not in TRACKING_PARAMS)
    path = u.path or "/"
    # A trailing slash is kept: servers may treat /pricing and /pricing/ as different pages and redirect between them.
    return urllib.parse.urlunsplit(("https", host, path, urllib.parse.urlencode(q), ""))


def registrable_domain(host: str) -> str:
    """Approximate registrable domain (last two labels; known two-level suffixes handled).
    Documented limitation: no full public-suffix list is bundled."""
    host = host.lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in {"co.uk", "com.au", "co.jp", "com.br", "co.in", "com.eg"}:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:]) if len(labels) >= 2 else host


def is_public_ip(ip: str) -> bool:
    a = ipaddress.ip_address(ip)
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        a = a.ipv4_mapped
    return a.is_global and not (a.is_multicast or a.is_reserved or a.is_loopback or a.is_link_local
                                or a.is_private or a.is_unspecified)


_NUMERIC_HOST = re.compile(r"(0x[0-9a-f]+|[0-9]+)(\.(0x[0-9a-f]+|[0-9]+))*", re.I)


def _looks_like_ip_literal(host: str) -> bool:
    """IPv6, dotted IPv4, and the decimal/hex/octal shorthand forms that resolvers accept (2130706433, 0x7f000001)."""
    return ":" in host or bool(_NUMERIC_HOST.fullmatch(host))


def default_resolver(host):
    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return sorted({i[4][0] for i in infos})


def validate_target(url: str, resolver=default_resolver):
    """Return (normalized_url, host, [public ips]) or raise UnsafeURL."""
    n = normalize_url(url)
    host = urllib.parse.urlsplit(n).hostname
    if host in {"localhost"} or host.endswith((".localhost", ".local", ".internal", ".lan")):
        raise UnsafeURL("local hostname")
    if not re.fullmatch(r"[a-z0-9.-]+", host):     # Phase 8 finding P8-F08: only plain ASCII hostnames (defence in depth)
        raise UnsafeURL("hostname has unusual characters")
    if _looks_like_ip_literal(host) or ":" in host:
        raise UnsafeURL("IP literal hosts are not allowed")
    try:
        ips = resolver(host)
    except OSError as e:
        raise FetchError("dns", str(e))
    if not ips:
        raise FetchError("dns", "no addresses")
    for ip in ips:
        if not is_public_ip(ip):
            raise UnsafeURL(f"resolves to non-public address ({ip})")
    return n, host, ips


class _PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, timeout):
        super().__init__(host, 443, timeout=timeout, context=ssl.create_default_context())
        self._ip = ip

    def connect(self):
        sock = socket.create_connection((self._ip, 443), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)


def real_transport(host, ip, path, headers, timeout, max_bytes):
    """Returns (status, headers dict, body bytes). Reads at most max_bytes+1."""
    c = _PinnedHTTPS(host, ip, timeout)
    try:
        c.request("GET", path, headers=headers)
        r = c.getresponse()
        body = r.read(max_bytes + 1)
        return r.status, {k.lower(): v for k, v in r.getheaders()}, body
    finally:
        c.close()


class SafeFetcher:
    def __init__(self, resolver=default_resolver, transport=real_transport, sleep=time.sleep,
                 clock=time.monotonic, min_delay=MIN_DELAY_S, max_bytes=MAX_BYTES, timeout=TIMEOUT_S,
                 respect_robots=True):
        self.resolver, self.transport, self.sleep, self.clock = resolver, transport, sleep, clock
        self.min_delay, self.max_bytes, self.timeout = min_delay, max_bytes, timeout
        self.respect_robots = respect_robots
        self._last = {}
        self._robots = {}

    def _pace(self, host):
        last = self._last.get(host)
        now = self.clock()
        if last is not None and now - last < self.min_delay:
            self.sleep(self.min_delay - (now - last))
        self._last[host] = self.clock()

    def _get(self, url):
        n, host, ips = validate_target(url, self.resolver)
        self._pace(host)
        p = urllib.parse.urlsplit(n)
        path = p.path + (("?" + p.query) if p.query else "")
        headers = {"Host": host, "User-Agent": USER_AGENT, "Accept": "text/html,text/plain,application/json,*/*;q=0.5",
                   "Accept-Encoding": "identity"}
        try:
            status, hdrs, body = self.transport(host, ips[0], path, headers, self.timeout, self.max_bytes)
        except (socket.timeout, TimeoutError):
            raise FetchError("timeout", host)
        except (OSError, ssl.SSLError, http.client.HTTPException) as e:
            raise FetchError("network", type(e).__name__)
        return n, host, status, hdrs, body

    def _robots_ok(self, url):
        host = urllib.parse.urlsplit(url).hostname
        rp = self._robots.get(host)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                _, _, status, _, body = self._get(f"https://{host}/robots.txt")
                if status == 200:
                    rp.parse(body.decode("utf-8", "replace").splitlines())
                elif status in (401, 403):
                    rp.disallow_all = True
                else:
                    rp.allow_all = True
            except FetchError:
                rp.allow_all = True  # robots unreachable: proceed, but we still pace requests
            self._robots[host] = rp
        return rp.can_fetch(USER_AGENT, url)

    def fetch(self, url):
        """Fetch one page. Returns dict with url, final_url, status, text, sha256, retrieved_at, redirects."""
        current, redirects = url, []
        for _ in range(MAX_REDIRECTS + 1):
            norm = normalize_url(current)
            if self.respect_robots and not self._robots_ok(norm):
                raise FetchError("robots", "disallowed by robots.txt")
            n, host, status, hdrs, body = self._get(norm)
            if status in (301, 302, 303, 307, 308):
                loc = hdrs.get("location")
                if not loc:
                    raise FetchError("redirect", "missing Location")
                current = urllib.parse.urljoin(n, loc)
                redirects.append(current)
                continue  # next loop re-validates (blocks redirects into private networks)
            if len(body) > self.max_bytes:
                raise FetchError("too_large", f">{self.max_bytes} bytes")
            if status in (401, 403, 407):
                raise FetchError("access_denied", str(status))  # never bypass access controls
            if status == 404 or status == 410:
                raise FetchError("not_found", str(status))
            if status >= 400:
                raise FetchError("http_error", str(status))
            text = body.decode("utf-8", "replace")
            ctype = hdrs.get("content-type", "")
            if "html" in ctype.lower() or text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
                text = html_to_text(text)
            return {"url": url, "final_url": n, "status": status, "text": text,
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "retrieved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "redirects": redirects, "content_type": hdrs.get("content-type", "")}
        raise FetchError("redirect", "too many redirects")
