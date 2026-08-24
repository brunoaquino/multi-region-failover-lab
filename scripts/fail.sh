#!/usr/bin/env bash
# Stop the primary origin. The resolver still answers it until the threshold.
set -euo pipefail
# shellcheck source=lib.sh
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"

echo "==> stop region-a (primary)"
compose stop region-a
