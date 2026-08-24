"""Static / read origin. The catalog is the same in every region on purpose."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
REGION = os.environ.get("REGION", "a")
OBJECT_NAME = os.environ.get("OBJECT_NAME", "catalog.json")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self._write(200, "text/plain; charset=utf-8", b"ok\n")
            return
        if path == "/asset":
            body = json.dumps(
                {
                    "ok": True,
                    "region": REGION,
                    "object": OBJECT_NAME,
                    "kind": "static-read",
                }
            ).encode("utf-8")
            self._write(200, "application/json", body)
            return
        self._write(404, "text/plain; charset=utf-8", b"not found\n")

    def _write(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Region", REGION)
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(
        f"origin region={REGION} on :{PORT}  /health  /asset",
        flush=True,
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
