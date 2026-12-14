#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/adb_connection.sh"
source "${PROJECT_ROOT}/scripts/lib/capabilities.sh"

command_exists adb ||
    die "adb not found"

SERIAL="${1:-${DEVICE_SERIAL:-}}"

[[ -n "${SERIAL}" ]] ||
    die "SERIAL or DEVICE_SERIAL is required"

# --------------------------------------------------
# Preconditions
# --------------------------------------------------

if ! adb_device_is_ready "${SERIAL}"; then

    die "Device is not READY in ADB mode: ${SERIAL}"

fi

# --------------------------------------------------
# Gather
# --------------------------------------------------

target_type="$(
    capability_target_type "${SERIAL}"
)"

manufacturer="$(
    capability_manufacturer "${SERIAL}"
)"

model="$(
    capability_model "${SERIAL}"
)"

product="$(
    capability_product "${SERIAL}"
)"

device="$(
    capability_deivce "${SERIAL}"
)"

android_version="$(
    capability_android_version "${SERIAL}"
)"

sdk="$(
    capability_sdk_level "${SERIAL}"
)"

abis="$(
    capability_abi_list "${SERIAL}"
)"

display_size="$(
    capability_display_size "${SERIAL}"
)"

display_density="$(
    capability_display_density "${SERIAL}"
)"

# --------------------------------------------------
# Output
# --------------------------------------------------

echo "=========================================="
echo " Android Device Capability Profile"
echo "=========================================="
echo

echo "Identity:"
echo "  Serial:         ${SERIAL}"
echo "  Type:           ${target_type}"
echo "  Manufacturer:   ${manufacturer}"
echo "  Model:          ${model}"
echo "  Product:        ${product}"
echo "  Device:         ${device}"

echo

echo "Platform:"
echo "  Android:        ${android_version}"
echo "  SDK:            ${sdk}"
echo "  ABI List:       ${abis}"

echo

echo "Display:"
echo "  Size:           ${display_size:unknown}"
echo "  Density:        ${display_density:-unknown}"

echo

echo "Selected Features:"

print_feature(){

    local feature="$1"
    local label="$2"

    if capability_has_feature \
        "${SERIAL}" \
        "${feature}"
    then

        printf '    %-18s yes\n'  "${label}"
    
    else

        printf '    %-18s no\n'   "${label}"  

    fi

}

print_feature \
    "android.hardware.camera" \
    "Camera"

print_feature \
    "android.hardware.camera.flash" \
    "Camera Flash"

print_feature \
    "android.hardware.location.gps" \
    "GPS"

print_feature \
    "android.hardware.bluetooth_le" \
    "Bluetooth LE"

print_feature \
    "android.hardware.nfc" \
    "NFC"

print_feature \
    "android.hardware.nfc" \
    "Touchscreen"

print_feature \
    "android.hardware.sensor.accelerometer" \
    "Acceleromoter"