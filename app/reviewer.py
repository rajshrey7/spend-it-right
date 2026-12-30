"""Render entry point. Authenticate before dispatching to the workspace."""
from base64 import b64decode
from binascii import Error
from hashlib import sha256
from hmac import compare_digest
from pathlib import Path
import os

os.environ.setdefault("LIVE_LLM","0")
from app.app import Handler, ThreadingHTTPServer, pools, snapshots, runtime


class Reviewer(Handler):
    def allowed(self):
        kind, _, value = self.headers.get("Authorization", "").partition(" ")
        if kind.lower() == "basic":
            try:
                user, _, password = b64decode(value, validate=True).partition(b":")
                if user == b"judge" and compare_digest(sha256(password).digest(), self.server.verifier):
                    return True
            except (ValueError, Error):
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Spend It Right"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def do_GET(self):
        if self.path == "/healthz":
            return self.send(b'{"ok":true}', "application/json")
        if self.allowed():
            super().do_GET()

    def do_POST(self):
        if self.allowed():
            super().do_POST()

    def log_request(self, code="-", size="-"):
        # Keep credentials, query strings and brief contents out of service logs.
        self.log_message("%s %s", self.command, code)


if __name__ == "__main__":
    digest = bytes.fromhex(os.environ["REVIEW_PASSWORD_SHA256"])
    if len(digest) != 32 or list(pools) != list(snapshots()):
        raise RuntimeError("Review configuration invalid")
    Path("work").mkdir(exist_ok=True)
    from src.planner.active import activate
    activate()
    runtime.warm()
    with ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "10000"))), Reviewer) as server:
        server.verifier = digest
        print("Review workspace ready", flush=True)
        server.serve_forever()
