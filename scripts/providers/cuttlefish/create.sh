#!/usr/bin/env bash

set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/../../lib/cuttlefish.sh"

cf_require_build

[[ "$(id -u)" != 0 ]] || cf_die "Do not extract as root"

cf_storage_check

python3 "$CF_ROOT/scripts/lib/cuttlefish_artifacts.py" stage
