#!/usr/bin/env bash

set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/../../lib/cuttlefish.sh"

cf_require_build

for number in "$CF_CPUS" "$CF_MEMORY_MB" "$CF_CREATE_TIMOUT" "$CF_BOOT_TIMEOUT" "$CF_EXPECTED_SDK"; do

    cf_positive_int "$number" || cf_die "Invalid numeric configuration"

done

bash "$CF_ROOT/scripts/host/check_cuttlefish_host.sh"

python3 "$CF_ROOT/scripts/lib/cuttlefish_artifacts.py" verify

mkdir -p "$CF_WORKSPACE/artifacts"

# Serialize this provider's starts. No support for concurrent manual cvd calls.

exec 9>"$CF_WORKSPACE/.cf-start.lock"

flock -n 9 || cf_die "Another deployment is starting"

logdir="$(mktemp -d "$CF_WORKSPACE/artifacts/boot-${CI_BUILD_ID}-XXXXX")"

cf_fleet > "$logdir/fleet-beflre.json"

python3 "$CF_ROOT/scripts/lib/cuttlefish_fleet.py" empty < "$logdir/fleet-before.json"

export ANDROID_HOST_OUT="$CF_HONE" ANDROID_PRODUCT_OUT="$CF_HOME"

# Keep normal login HOME; matches the 1.60.2 system CLI deployment.

cd "$CF_HONE"

if ! timeout --kill-after=10s "${CF_CREATE_TIMEOUT}s" "$CF_CVD_BIN" create \
    --host_path="$CF_HOME" \
    --product_path="$CF_HOME" \
    --num_instances=1 \
    --cpus="$CF_CPUS" \
    --memory_mb="$CF_MEMORY_MB" \
    --gpu_mode="$CF_GPU_MODE" \
    --enable_sandbox=true \
    9>&- 2>&1 | tee "$logdir/create.log"; then
    
    cf_fleet > "$logdir/fleet-after.json" || true
    
    cf_die "CVD create failed; inspect $logdir; no automatic retry/reset"
fi

cf_fleet > "$logdir/fleet-after.json"

serial="$(python3 "$CF_ROOT/scripts/lib/cuttlefish_fleet.py" serial < "$logdir/fleet-after.json")"

adb="$CF_HOME/bin/adb"

# Never kill/restart shared ADB server; use fleet-derived endpoint only.

timeout 10s "$adb" connect "$serial" | tee "$logdir/adb-connect.log" || true

if ! bash "$CF_ROOT/scripts/common/wait_for_boot.sh" "$adb" "$serial" "$CF_BOOT_TIMEOUT" "$CF_EXPECTED_SDK" | tee "$logdir/boot.log"; then

    cf_die "Boot validation failed; inspect $logdir and fleet instance_dir"

fi

timeout 10s "$adb" -s "$serial" shell getprop ro.build.fingerprint > "$logdir/fingerprint.txt"

timeout 10s "$adb" -s "$serial" shell getprop ro.product.cpu.abi > "$logdir/abi.txt"

echo "Cuttlefish deployment ready. Evidence: $logdir"