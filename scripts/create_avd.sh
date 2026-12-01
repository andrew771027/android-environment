#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/config/android.env"
source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/platform.sh"

HOST_OS="$(detect_os)"
HOST_ARCH="$(detect_arch)"

ANDROID_IMAGE_ARCH="$(
    resolve_system_image_arch \
        "${HOST_OS}" \
        "${HOST_ARCH}"
)"

SYSTEM_IMAGE="system-images;android-${ANDROID_API_LEVEL};${SYSTEM_IMAGE_FLAVOR};${ANDROID_IMAGE_ARCH}"
IMAGE_DEVICES_XML="${ANDROID_HOME%/}/system-images/android-${ANDROID_API_LEVEL}/${SYSTEM_IMAGE_FLAVOR}/${ANDROID_IMAGE_ARCH}/devices.xml"

run_avdmanager(){
    local diagnostics status=0

    # Keep stdout connected to the caller and capture only stderr.
    {
        diagnostics="$(avdmanager "$@" 2>&1 >&3 3>&-)" || status=$?
    } 3>&1

    if [[ -z "${diagnostics}" ]]; then
        return "${status}"
    fi

    if [[ "${status}" -eq 0 && ! -e "${IMAGE_DEVICES_XML}" && ! -L "${IMAGE_DEVICES_XML}" ]]; then
        local line
        while IFS= read -r line; do
            case "${line}" in
                "Error: Could not load devices from ${IMAGE_DEVICES_XML}"|"Error: ${IMAGE_DEVICES_XML}")
                    continue
                    ;;
            esac
            printf '%s\n' "${line}" >&2
        done <<< "${diagnostics}"
    else
        printf '%s\n' "${diagnostics}" >&2
    fi

    return "${status}"
}


echo "======================================"
echo " Create Android AVD"
echo "======================================"

echo
echo "name:   ${AVD_NAME}"
echo "device: ${AVD_DEVICE}"
echo "image:  ${SYSTEM_IMAGE}"


# ------------------------------------------
# Validate required tools
# ------------------------------------------

if ! command_exists avdmanager; then
    die "avdmanager not found."
fi

if ! command_exists emulator; then
    die "emulator not found."
fi


# ------------------------------------------
# Validate system image
# ------------------------------------------

if ! package_is_installed "${SYSTEM_IMAGE}"; then

    die "System image not installed:

${SYSTEM_IMAGE}

Run:

make install-sdk"
fi


# ------------------------------------------
# Idempotent AVD creation
# ------------------------------------------

avd_list="$(emulator -list-avds)" || die "Unable to list AVDs with emulator"
if grep -Fxq "${AVD_NAME}" <<< "${avd_list}"; then

    log_ok "AVD already exists: ${AVD_NAME}"

    exit 0
fi


# ------------------------------------------
# Validate hardware profile
# ------------------------------------------

device_list="$(run_avdmanager list device -c)" || die "Unable to list hardware profiles"
if grep -Fxq "${AVD_DEVICE}" <<< "${device_list}"; then

    log_ok "Hardware profile found: ${AVD_DEVICE}"

else

    die "Hardware profile not found: ${AVD_DEVICE}"

fi


# ------------------------------------------
# Create AVD
# ------------------------------------------

echo
log_info "Creating AVD: ${AVD_NAME}"

run_avdmanager create avd \
    -n "${AVD_NAME}" \
    -k "${SYSTEM_IMAGE}" \
    -d "${AVD_DEVICE}" <<< "no"


# ------------------------------------------
# Validate result
# ------------------------------------------

avd_list="$(emulator -list-avds)" || die "Unable to list AVDs after creation"
if grep -Fxq "${AVD_NAME}" <<< "${avd_list}"; then

    log_ok "AVD created: ${AVD_NAME}"

else

    echo "ANDROID_AVD_HOME=${ANDROID_AVD_HOME:-<unset>}" >&2
    echo "ANDROID_USER_HOME=${ANDROID_USER_HOME:-<unset>}" >&2
    echo "ANDROID_EMULATOR_HOME=${ANDROID_EMULATOR_HOME:-<unset>}" >&2
    echo "ANDROID_SDK_HOME=${ANDROID_SDK_HOME:-<unset>}" >&2
    echo "HOME=${HOME}" >&2
    printf 'emulator -list-avds output:\n%s\n' "${avd_list}" >&2
    avdmanager list avd >&2 || true

    die "AVD creation failed: ${AVD_NAME}"

fi
