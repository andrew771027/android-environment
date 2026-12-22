#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/provisioning.sh"

command_exists adb ||
    die "adb not found"

command_exists fastboot ||
    die "fastboot not found"

SERIAL="${1:-${DEVICE_SERIAL:-}}"

[[ -n "${SERIAL}" ]] ||
    die "SERIAL or DEVICE_SERIAL is required"


echo "=========================================="
echo " Android Device Provisioning Preflight"
echo "=========================================="
echo

echo "[INFO] Serial: ${SERIAL}"

set +e

mode="$(
    detect_provisioning_mode \
        "${SERIAL}"
)"

mode_rc=$?

set -e

echo "[INFO] Mode: ${mode}"


case "${mode}" in 

    android)

        echo
        log_ok "Device is running Android"

        echo
        echo "Provisioning mytation is not performed."
        echo "Use bootloader lifecycle explicitly before"
        echo "running provisioning operations."

        ;;

    fastboot)

        echo

        product="$(
            fastboot_product "${SERIAL}"
        )"

        slot="$(
            fastboot_current_slot  ${SERIAL}"
        )"

        unlocked="$(
            fastboot_unlocked_value \
                "${SERIAL}"
        )"

        echo "Fastboot: metadata:"
        echo "  Product:        ${product:-unknown}"
        echo "  Current slot:   ${slot:-unknown}"
        echo "  Unlocked:       ${unlocked:-unknown}"

        ;;
    
    *)

        die "Unable to determine provisioning mode for ${SERIAL}"

        ;;
esac

[[ "${mode_rc}" -eq 0 ]] ||
    exit "${mode_rc}"


echo
echo "=========================================="
echo " Provisioning Preflight Completed"
echo "=========================================="