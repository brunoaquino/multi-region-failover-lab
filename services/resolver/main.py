"""DNS failover analog: health checks, then a new answer. Clients still cache."""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
PRIMARY_NAME = os.environ.get("PRIMARY_NAME", "a")
STANDBY_NAME = os.environ.get("STANDBY_NAME", "b")
PRIMARY_URL = os.environ.get("PRIMARY_URL", "http://127.0.0.1:8081").rstrip("/")
STANDBY_URL = os.environ.get("STANDBY_URL", "http://127.0.0.1:8082").rstrip("/")
TTL_SECONDS = float(os.environ.get("TTL_SECONDS", "2"))
HEALTH_INTERVAL = float(os.environ.get("HEALTH_INTERVAL", "1"))
UNHEALTHY_THRESHOLD = int(os.environ.get("UNHEALTHY_THRESHOLD", "2"))
HEALTH_TIMEOUT = float(os.environ.get("HEALTH_TIMEOUT", "0.4"))

_lock = threading.Lock()
_active = PRIMARY_NAME
_primary_failures = 0
_primary_healthy = True


def _ping(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url}/health", timeout=HEALTH_TIMEOUT) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def _health_loop() -> None:
    global _active, _primary_failures, _primary_healthy
    while True:
        ok = _ping(PRIMARY_URL)
        with _lock:
            _primary_healthy = ok
            if ok:
                _primary_failures = 0
                _active = PRIMARY_NAME
            else:
                _primary_failures += 1
                if _primary_failures >= UNHEALTHY_THRESHOLD:
                    _active = STANDBY_NAME
        time.sleep(HEALTH_INTERVAL)


def snapshot() -> dict[str, object]:
    with _lock:
        return {
            "region": _active,
            "ttl_seconds": TTL_SECONDS,
            "primary_healthy": _primary_healthy,
            "primary_failures": _primary_failures,
            "health_interval_seconds": HEALTH_INTERVAL,
            "unhealthy_threshold": UNHEALTHY_THRESHOLD,
            "mode": "active-passive",
        }


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self._write(200, "text/plain; charset=utf-8", b"ok\n")
            return
        if path in ("/resolve", "/state"):
            body = json.dumps(snapshot()).encode("utf-8")
            self._write(200, "application/json", body)
            return
        self._write(404, "text/plain; charset=utf-8", b"not found\n")

    def _write(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    thread = threading.Thread(target=_health_loop, name="health", daemon=True)
    thread.start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(
        f"resolver on :{PORT}  primary={PRIMARY_URL}  standby={STANDBY_URL}  "
        f"ttl={TTL_SECONDS}s  interval={HEALTH_INTERVAL}s  "
        f"threshold={UNHEALTHY_THRESHOLD}",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
