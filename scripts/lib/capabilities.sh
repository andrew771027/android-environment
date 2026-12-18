#!/usr/bin/env bash

# Android Environment v0.5.5
# Device capability detection helpers

# --------------------------------------------------
# Generic ADB property
# --------------------------------------------------


capability_getprop(){

    local serial="${1:?serial required}"
    local property="${2:?property required}"

    adb -s "${serial}" \
        shell getprop "${property}" \
        2>/dev/null |
        tr -d '\r\n'

}

# --------------------------------------------------
# Identity
# --------------------------------------------------

capability_manufacturer(){

    capability_getprop \
        "$1" \
        "ro.product.manufacturer"
}

capability_model(){

    capability_getprop \
        "$1" \
        "ro.product.model"
}

capability_device(){

    capability_getprop \
        "$1" \
        "ro.product.device"
}

capability_target_type(){

    local serial="${1:?serial required}"

    if [[ "${serial}" == emulator-* ]]; then
        echo "emulator"
    else
        echo "physical"
    fi

}

# --------------------------------------------------
# Platform
# --------------------------------------------------

capability_android_version(){

    capability_getprop \
        "$1" \
        "ro.build.version.release"

}

capability_sdk_level (){

    capability_getprop \
        "$1" \
        "ro.build.version.sdk"

}

capability_abi_list(){

    capability_getprop \
        "$1" \
        "ro.product.cpu.abilist"

}

# --------------------------------------------------
# Package Manager features
# --------------------------------------------------

capability_features(){

    local serial="${1:?serial required}"

    adb -s "${serial}" \
        shell pm list features \
        2>/dev/null |
        tr -d '\r' |
        sed -n 's/^feature://p'

}

capability_has_feature(){

    local serial="${1:?serial required}"
    local expected="${2:?feature required}"

    capability_features "${serial}" |
        grep -Fxq "${expected}"
}

# --------------------------------------------------
# Display
# --------------------------------------------------

capability_display_size(){

    local serial="${1:?serial required}"

    adb -s "${serial}" \
        shell wm size \
        2>/dev/null |
        tr -d '\r' |
        sed -n \
            's/^Physical size: //p' |
        head -n 1

}

capability_display_density(){

    local serial="${1:?serial required}"

    adb -s "${serial}" \
        shell wm density \
        2>/dev/null |
        tr -d '\r'  |
        sed -n \
            's/^Physical density: //p' |
        head -n 1
}