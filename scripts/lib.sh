# shellcheck shell=bash
# Shared compose helpers. Sourced by the other scripts; not executed alone.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RESOLVE_URL="${RESOLVE_URL:-http://127.0.0.1:18180/resolve}"
PRIMARY_ASSET="${PRIMARY_ASSET:-http://127.0.0.1:18181/asset}"
STANDBY_ASSET="${STANDBY_ASSET:-http://127.0.0.1:18182/asset}"
export PYTHONPATH="${ROOT}/src"

compose() {
  docker compose --project-directory "$ROOT" "$@"
}

wait_ready() {
  python3 - <<'PY'
import json
import sys
import time
import urllib.error
import urllib.request

resolve = "http://127.0.0.1:18180/resolve"
primary = "http://127.0.0.1:18181/asset"
standby = "http://127.0.0.1:18182/asset"


def get(url: str) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=1) as response:
            if response.status != 200:
                return None
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return None


for _ in range(60):
    answer = get(resolve)
    a = get(primary)
    b = get(standby)
    if (
        answer
        and answer.get("region") == "a"
        and a
        and a.get("region") == "a"
        and b
        and b.get("region") == "b"
    ):
        sys.exit(0)
    time.sleep(1)
print("resolver did not answer region a with both origins up", file=sys.stderr)
sys.exit(1)
PY
}
