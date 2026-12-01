"""Local mock of the Telegram Bot API for runtime integration tests. Records every call to a JSON-lines file. Listens on 127.0.0.1 only."""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

LOG = sys.argv[1]


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        method = self.path.rsplit("/", 1)[-1]
        with open(LOG, "a") as f:
            f.write(json.dumps({"method": method, "body": body}) + "\n")
        res = {"invite_link": "https://t.me/+mock"} if method == "createChatInviteLink" else {}
        out = json.dumps({"ok": True, "result": res}).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out)

    def log_message(self, *a):
        pass


HTTPServer(("127.0.0.1", 8991), H).serve_forever()
