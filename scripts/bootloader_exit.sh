#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/bootloader.sh"

command_exists adb ||
    die "adb not found"

command_exists fastboot ||
    die "fastboot not found"

SERIAL="${1:-${DEVICE_SERIAL:-}}"

[[ -n "${SERIAL}" ]] ||
    die "SERIAL or DEVICE_SERIAL is required"

TIMEOUT="${ADB_WAIT_TIMEOUT:-60}"

echo "=========================================="
echo " Return Device to Android"
echo "=========================================="
echo

echo "[INFO] Serial: ${SERIAL}"


# --------------------------------------------------
# Precondition
# --------------------------------------------------

if ! fastboot_serial_ready "${SERIAL}"; then

    die "Device is not READY in Fastboot mode: ${SERIAL}"

fi

log_ok "Fastbot device is ready"

# --------------------------------------------------
# Transition
# --------------------------------------------------

echo
echo "[INFO] Rebooting device into Android"

reboot_to_android "${SERIAL}"

# --------------------------------------------------
# Wait
# --------------------------------------------------

echo "[INFO] Waiting for ABD..."

if ! wait_for_adb \
    "${SERIAL}"\
    "${TIMEOUT}"
then

    die "Timed out waiting for ADB: ${SERIAL}"

fi

log_ok "ADB device is ready"

echo
echo "=========================================="
echo " Android Return PASSED"
echo "=========================================="