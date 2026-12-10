#!/usr/bin/env bash

# Android Environment v0.5.3
# Multi-device inventory and deterministic selection.

# --------------------------------------------------
# Inventory
# --------------------------------------------------

list_adb_inventory(){

    adb devices |
        awk '
            NR > 1 &&
            NF >= 2 {
                print $1 "\t" $2
            }
        '
}

device_type_for_serial(){

    local serial="${1:?serial required}"

    if [[ "${serial}" == emulator-* ]]; then

        echo "emulator"
    
    else

        echo "physical"
    
    fi

}

inventory_with_type(){

    local serial
    local state
    local type

    while IFS=$'\t' read -r serial state; do

        [[ -n "${serial}" ]] || continue

        type="$(device_type_for_serial "${serial}")"

        printf '%s\t%s\t%s\n' \
            "${serial}" \
            "${type}" \
            "${state}"
        
    done < <(list_adb_inventory)

}

# --------------------------------------------------
# Ready devices
# --------------------------------------------------

list_ready_devices(){

    inventory_with_type |
        awk -F '\t' '
            $3 == "device" {
                print $1
            }
        '
}

ready_device_count(){

    list_ready_devices |
        awk '
            NF {
                count++
            }

            END {
                print count + 0

            }
        '
}

# --------------------------------------------------
# Lookup
# --------------------------------------------------

inventory_state_for_serial(){

    local expected="${1:?serial required}"

    inventory_with_type |
        awk -F '\t' -v target="${expected}" '
            $1 == target {
                print $3
                exit
            }
        '
}

inventory_type_for_serial(){

    local expected="${1:?serial required}"

    inventory_with_type |
        awk -F '\t' -v target="${expected}" '
            $1 == target {
                print $2
                exit
            }
        '
}

inventory_contains_serial(){

    local serial="${1:?serial required}"

    [[ -n "$(inventory_state_for_serial "${serial}")" ]]

}

# --------------------------------------------------
# Requested serial resolution
# --------------------------------------------------

resolve_requested_serial(){

    local cli_serial="${1:-}"
    local env_serial="${DEVICE_SERIAL:-}"

    if [[ -n "${cli_serial}" &&
          -n "${env_serial}" &&
          "${cli_serial}" != "${env_serial}" ]]
    then

        return 2
    
    fi

    if [[ -n "${cli_serial}" ]];then

        printf '%s\n' "${cli_serial}"

        return 0
    
    fi

    if [[ -n "${env_serial}" ]];then

        printf '%s\n' "${env_serial}"

        return 0
    
    fi

    return 1
}

# --------------------------------------------------
# Deterministic selection
# --------------------------------------------------

select_device_deterministically(){

    local requested_serial="${1:-}"

    # Explicit selection
    if [[ -n "${requested_serial}" ]];then

        if ! inventory_contains_serial "${requested_serial}"; then

            return 3
        
        fi

        local state

        state="$(
        
            inventory_state_for_serial \
                "${requested_serial}"

        )"

        if [[ "${state}" != "device" ]]; then

            return 4
        
        fi

        printf '%s\n' "${requested_serial}"

        return 0
    
    fi

    # Automatic selection only when exactly one READY target exists.
    local count

    count="$(ready_device_count)"

    if [[ "${count}" -eq 0 ]]; then

        return 5
    
    fi

    if [[ "${count}" -gt 1 ]]; then

        return 6
    
    fi

    list_ready_devices

}