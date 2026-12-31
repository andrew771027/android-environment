#!/usr/bin/env bash

set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/../../lib/cuttlefish.sh"

cf_require_build

python3 "$CF_ROOT/scripts/lib/cuttlefish_artifacts.py" validate
