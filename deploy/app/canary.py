"""The canary: a tiny HTTP service for the factory's scripted issues to change.

Standard library only. The Deployment mounts this file from a ConfigMap, so a merge to main
is the whole deploy.
"""

import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_GREETING = "hello from the canary"
DEFAULT_PORT = 8000


def respond(path: str, greeting: str) -> tuple[int, dict[str, str]]:
    """The status and JSON body for a GET of `path`."""
    if path == "/healthz":
        return 200, {"status": "ok"}
    if path == "/":
        return 200, {"app": "canary", "greeting": greeting}
    return 404, {"error": "not found"}


class Handler(BaseHTTPRequestHandler):
    server: "CanaryServer"

    def do_GET(self) -> None:
        path = self.path.partition("?")[0]
        status, body = respond(path, self.server.greeting)
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        # The probes ask every few seconds; their successes would bury the other lines.
        if self.path == "/healthz" and code == 200:
            return
        super().log_request(code, size)


class CanaryServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], greeting: str) -> None:
        super().__init__(address, Handler)
        self.greeting = greeting


def main() -> None:
    # As PID 1 the process gets no default SIGTERM action, so a rollout would wait out the
    # grace period without this.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    greeting = os.environ.get("CANARY_GREETING", DEFAULT_GREETING)
    port = int(os.environ.get("CANARY_PORT", DEFAULT_PORT))
    with CanaryServer(("", port), greeting) as server:
        print(f"canary listening on :{server.server_port}, greeting {greeting!r}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
