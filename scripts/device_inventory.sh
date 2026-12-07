#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

source "${PROJECT_ROOT}/scripts/lib/common.sh"
source "${PROJECT_ROOT}/scripts/lib/multi_device.sh"

command_exists adb ||
    die "adb not found"

echo "=========================================="
echo " Android Device Inventory"
echo "=========================================="
echo

printf '%-22s %-12s %-14s\n' \
    "SERIAL" \
    "TYPE" \
    "STATE"

printf '%-22s %-12s %-14s\n' \
    "------" \
    "----" \
    "-----"

count=0

while IFS=$'\t' read -r serial type state; do

    [[ -n "${serial}" ]] || continue

    printf '%-22s %-12s %-14s\n' \
        "${serial}" \
        "${type}" \
        "${state}"
    
    ((count += 1))

done < <(inventory_with_type)

echo

echo "Total devices: ${count}"