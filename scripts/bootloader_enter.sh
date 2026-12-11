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

TIMEOUT="${FASTBOOT_WAIT_TIMEOUT:-30}"


echo "=========================================="
echo " Enter Android Bootloader"
echo "=========================================="
echo

echo "[INFO] Serial: ${SERIAL}"

# --------------------------------------------------
# Precondition
# --------------------------------------------------

if ! adb_serial_ready "${SERIAL}"; then

    die "Device is not READY in ADB mode: ${SERIAL}"

fi

log_ok "ADB device is ready"

# --------------------------------------------------
# Transition
# --------------------------------------------------

echo
echo "[INFO] Rebooting device into bootloader"

reboot_to_bootloader "${SERIAL}"

# --------------------------------------------------
# Wait
# --------------------------------------------------

echo "[INFO] Waiting for Fastboot..."

if ! wait_for_fastboot \
    "${SERIAL}" \
    "${TIMEOUT}"
then

    die "Timed out waiting for Fastboot: ${SERIAL}"

fi

log_ok "Fastboot device is ready"

echo
echo "=========================================="
echo " Bootloader Transition PASSED"
echo "=========================================="