#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/bootloader.sh"

SERIAL="${1:${DEVICE_SERIAL:-}}"

[[ -n "${SERIAL}" ]] || {
    echo "[ERROR] SERIAL required >&2
    exit 1
}

echo "=========================================="
echo " ADB <-> Fastboot Lifecycle Test"
echo "=========================================="
echo

"${PROJECT_ROOT}/scripts/lib/bootloader_enter.sh" \
    "${SERIAL}"

echo


"${PROJECT_ROOT}/scripts/lib/bootloader_exit.sh" \
    "${SERIAL}"


echo
echo "=========================================="
echo " Lifecycle PASSED"
echo "=========================================="