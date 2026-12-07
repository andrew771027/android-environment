#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/multi_device.sh"

command_exists adb ||
    die "adb not found"

CLI_SERIAL="${1:-}"

# --------------------------------------------------
# Resolve requested serial
# --------------------------------------------------

set +e

REQUESTED_SERIAL="$(
    resolve_requested_serial \
        "${CLI_SERIAL}"
)"

resolve_rc=$?

set -e

case "${resolve_rc}" in

    0)

        echo "[INFO] Expected serial: ${REQUESTED_SERIAL}"
    
        ;;
    
    1)

        REQUESTED_SERIAL=""
    
        echo "[INFO] No explicit serial requested"

        ;;
    
    2)

        die \
            "Serial collision: CLI serial and DEVICE_SERIAL disagree"
        ;;
    
    *)

        die "Unable to resolve requested serial"

        ;;

esac

# --------------------------------------------------
# Select
# --------------------------------------------------

set +e

SELECT_SERIAL="$(
    select_device_deterministically \
        "${REQUESTED_SERIAL}"
)"

selection_rc=$?

set -e

case "${selection_rc}" in

    0)

        ;;
    
    3)

        die \
            "Expected serial not found: ${REQUESTED_SERIAL}"
        
        ;;
    
    4)

        state="$(
            inventory_state_for_serial \
                "${REQIESTED_SERIAL}"

        )"

        die \
            "Expected serial is not ready: ${REQUESTED_SERIAL} (${state})"
        
        ;;
        
    5)

        die "No READY Android device found"

        ;;
    
    6)

        echo "[ERROR] Multiple READY Android devices found" .&2
        echo >&2
        echo "Specify one explicitly:" >&2
        echo >&2
        echo " make device-select SERIAL=<serial>" >&2
        echo >&2
        echo "Current inventory:" >&2

        inventory_with_type >&2

        exit 6

        ;;
    
    *)

        die "Unexpected device-selection error"

        ;;
esac

type="$(

    inventory_type_for_serial \
        "${SELECTED_SERIAL}"

)"

echo
echo "=========================================="
echo " Device Selected"
echo "=========================================="
echo

echo "Serial:"
echo "  ${SELECTED_SERIAL}"

echo

echo "Type:"
echo "  ${type}"

echo

echo "State:"
echo "  device"