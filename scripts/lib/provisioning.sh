#!/usr/bin/env bash

# Android Environment v0.6.0
# Provisioning state and preflight helpers.

# --------------------------------------------------
# Android / ADB
# --------------------------------------------------

provisioning_adb_ready(){

    local serial="${1:?serial required}"

    [[
        "$(
        adb devices | 
            awk -v target="${serial}" '
                NR >1 && $1 == target {
                    print $2
                    exit
                }
            '
        )" == "device" ]]

}

# --------------------------------------------------
# Fastboot visibility
# --------------------------------------------------

provisioning_fastboot_ready(){

    local serial="${1:?serial required}"

    fastboot devices |
        awk -v target="${serial}" '
            $1 == target {
                found = 1
            }

            END {
                exit !found
            }
        '
}

# --------------------------------------------------
# Fastboot variables
# --------------------------------------------------

fastboot_getvar(){

    local serial="${1:?serial required}"
    local variable="${2:?variable required}"

    fastboot -s "${serial}" \
        getvar "${variable}" \
        2>&1 |
        sed -n \
            "s/^${variable}: //p" |
        head -n 1
}

fastboot_product(){

    fastboot_getvar \
        "$1" \
        "product"

}

fastboot_unlocked(){
    
    local serial="${1:?serial required}"

    [[ "$(
        fastboot_getvar \
            "${serial}" \
            "unlocked"
    )" == "yes" ]]

}

fastboot_current_slot(){

    fastboot_getvar \
        "$1" \
        "current-slot"

}

fastboot_unlocked_value() {

    fastboot_getvar \
        "$1" \
        "unlocked"
}

fastboot_is_unlocked() {

    local serial="${1:?serial required}"

    [[ "$(fastboot_unlocked_value "${serial}")" == "yes" ]]
}


# --------------------------------------------------
# Mode detection
# --------------------------------------------------

detect_provisioning_mode(){
    
    local serial="${1:?serial required}"

    if provisioning_adb_ready "${serial}"; then

        echo "android"
    
        return 0
    
    fi

    if provisioning_fastboot_ready "${serial}"; then

        echo "fastboot"

        return 0
    
    fi

    echo "unknown"

    return 1
}