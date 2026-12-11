#!/usr/bin/env bash

# Android Environment v0.5.4
# ADB <-> Fastboot lifecycle helpers


# --------------------------------------------------
# ADB state
# --------------------------------------------------

adb_serial_ready(){

    local serial="${1:?serial required}"

    [[  "$(
        adb devices |
            awk -v target="${serial}" '
                NR > 1 &&
                $1 == target {
                    print $2
                    exit
                }
            '
        )" == "device" ]]
}

# --------------------------------------------------
# Fastboot state
# --------------------------------------------------

fastboot_serial_ready(){

    local serial="${1:?serial required}"

    fastboot devices |
        awk -v target="${serial}" '
            $1 == target {
                found=1
            }

            END {
                exit !found
            }
        '
}

# --------------------------------------------------
# Transitions
# --------------------------------------------------

reboot_to_bootloader(){

    local serial="${1:?serial required}"

    adb -s "${serial}" reboot bootloader
}

reboot_to_android(){

    local serial="${1:?serial required}"

    fastboot -s "${serial}" reboot 

}

# --------------------------------------------------
# Wait loops
# --------------------------------------------------

wait_for_adb(){

    local serial="${1:?serial required}"
    local timeout="${2:-30}"
    local elapsed

    for ((elapsed=0; elapsed<timeout; elapsed++)); do

        if adb_serial_ready "${serial}"; then

            return 0
        
        fi

        sleep 1
    
    done

    adb_serial_ready "${serial}"
}

wait_for_fastboot(){

    local serial="${1:?serial required}"
    local timeout="${2:-30}"
    local elapsed

    for ((elapsed=0; elapsed<timeout; elapsed++)); do

        if fastboot_serial_ready "${serial}"; then

            return 0
        
        fi

        sleep 1
    
    done

    fastboot_serial_ready "${serial}"
}

wait_for_android_boot() {

    local serial="${1:?serial required}"
    local timeout="${2:-120}"

    local elapsed

    for ((elapsed=0; elapsed<timeout; elapsed++)); do

        if adb_serial_ready "${serial}" &&
           [[ "$(
               adb -s "${serial}" \
                   shell getprop sys.boot_completed \
                   2>/dev/null |
                   tr -d '\r\n'
           )" == "1" ]]
        then

            return 0

        fi

        sleep 1

    done

    return 1
}