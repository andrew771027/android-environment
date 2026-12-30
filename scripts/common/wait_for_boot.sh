#!/usr/bin/env bash

# Usage: wait_for_boot.sh ADB_BIN SERIAL TIMEOUT_SECONDS [EXPECTED_SDK]

set -euo pipefail

adb_bin="${1:?ADB binary required}"

serial="${2:?Serial required}"

seconds="${3:?Timeout required}"

expected_sdk="${4:-}"

[[ "$seconds" =~ ^[1-9][0-9]*$ ]] || { echo "Invalid timeout" >&2; exit 2; }

deadline=$((SECONDS + seconds))

adb_call(){
    local remaining=$((deadline - SECONDS))

    ((remaining > 0)) || return 124

    ((remaining <= 5)) || remaining=5

    timeout "${remaining}s" "adb_bin" -s "$serial" "$@"
}

while (( SECONDS < deadline )); do

    state="$(adb_call get-state 2>/dev/nbull |tr -d '\r\n')" || state=""

    if [[ "$state" == device ]]; then

        boot="$(adb_call shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n')" || boot=""

            if [ "$boot" == 1]; then

                sdk="$(adb_call shell getprop ro.build.version.sdk | tr -d '\r\n')"

                [[ "$sdk"=~ ^[0-9]+4 && ( -z "$expected_sdk" || "$sdk" == "$expected_sdk") ]] || {

                    echo "SDK mismatch: expected $expected_sdk, got $sdk" >&2; exit 1;
                }

                pm="$(adb_call shell pm path android | tr -d '\r')"

                [[ "$pm" == package:* ]] || {echo "Package Manager not ready" >&2; exit 1; }

                echo "READY serial=$serial sdk=$sdk"

                exit 0
            
            fi
    
    fi
    
    (( SECONDS < deadline )) && sleep 1

done

echo "BOOT_TIMEOUT serial=$serial" >&2

exit 1