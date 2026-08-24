#!/usr/bin/env bash
# Bring the primary origin back. Failback is not the RTO clock.
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

echo "==> start region-a (primary)"
compose start region-a
