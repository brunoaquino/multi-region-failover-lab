#!/usr/bin/env bash
# Full laptop game day: baseline on region-a → stop it → cached client to region-b.
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

mkdir -p "${ROOT}/var"

echo "==> reset compose (lab only)"
compose down -v --remove-orphans >/dev/null
compose up -d --wait --build
wait_ready

echo "==> baseline (region-a)"
python3 -m failover_lab baseline \
  --resolve "${RESOLVE_URL}" \
  --map a=http://127.0.0.1:18181 \
  --map b=http://127.0.0.1:18182 \
  --expect-region a \
  --out "${ROOT}/var/baseline.json"

echo "==> drill (cache region-a, stop it, wait for region-b)"
python3 -m failover_lab drill \
  --resolve "${RESOLVE_URL}" \
  --map a=http://127.0.0.1:18181 \
  --map b=http://127.0.0.1:18182 \
  --from-region a \
  --to-region b \
  --kill-cmd "${ROOT}/scripts/fail.sh" \
  --out "${ROOT}/var/failover.json"

python3 -m failover_lab report \
  --baseline "${ROOT}/var/baseline.json" \
  --failover "${ROOT}/var/failover.json" \
  --out "${ROOT}/lab-report.json"

echo "==> lab-report.json written. Production RTO and cost stay [FILL IN]."
