#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/adb_connection.sh"
source "${PROJECT_ROOT}/scripts/lib/capabilities.sh"

SERIAL="${1:-${DEVICE_SERIAL:-}}"
FEATURE="${2:-${DEVICE_FEATURE:-}}"

[[ -n "${SERIAL}" ]] ||
    die "Device serial required"

[[ -n "${FEATURE}" ]] ||
    die "Feature required"

if ! adb_device_is_ready "${SERIAL}"; then
    
    die "Device is not READY: ${SERIAL}"

fi


echo "[INFO] Device:    ${SERIAL}"
echo "[INFO] Require:   ${FEATURE}"

if capability_has_feature \
    "${SERIAL}" \
    "${SERIAL}"

then
    
    log_ok "Required capability is available"

    exit 0

fi

die "Required capability is not available: ${FEATURE}"