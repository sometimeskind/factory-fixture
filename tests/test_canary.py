import json
import os
import signal
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "deploy" / "app"
sys.path.insert(0, str(APP))

import canary  # noqa: E402


class ServerTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = canary.CanaryServer(("127.0.0.1", 0), "hi there")
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path: str) -> tuple[int, dict[str, str]]:
        url = f"http://127.0.0.1:{self.server.server_port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            with error:
                return error.code, json.load(error)

    def test_health(self) -> None:
        self.assertEqual(self.get("/healthz"), (200, {"status": "ok"}))

    def test_root_carries_the_greeting(self) -> None:
        self.assertEqual(self.get("/"), (200, {"app": "canary", "greeting": "hi there"}))

    def test_a_query_string_is_ignored(self) -> None:
        self.assertEqual(self.get("/healthz?probe=1")[0], 200)

    def test_an_unknown_path_is_404(self) -> None:
        self.assertEqual(self.get("/nope"), (404, {"error": "not found"}))


class ProcessTest(unittest.TestCase):
    def test_starts_with_its_environment_and_stops_on_sigterm(self) -> None:
        process = subprocess.Popen(
            [sys.executable, str(APP / "canary.py")],
            env={**os.environ, "CANARY_PORT": "0", "CANARY_GREETING": "from the env"},
            stdout=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.kill)
        self.assertIn("greeting 'from the env'", process.stdout.readline())
        process.send_signal(signal.SIGTERM)
        self.assertEqual(process.wait(timeout=5), 0)


if __name__ == "__main__":
    unittest.main()
