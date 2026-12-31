#!/usr/bin/env bash
# shellcheck shell=bash

CF_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

source "$CF_ROOT/config/cuttlefish.env"

# -----------------------------------------
# Report a deployment error
# -----------------------------------------

cf_die(){

    printf '[ERROR] %s\n' "$*" >&2

    exit 1

}

# -----------------------------------------
# Resolve the build directory
# -----------------------------------------

cf_require_build(){

    [[ "$CF_BUILD_ID" =~ ^[0-9]+$ ]] || cf_die "Set numeric CF_BUILD_ID"

    CF_HOME="$CF_WORKSPACE/instances/$CF_BUILD_ID"

}

# -----------------------------------------
# Check for a positive integer
# -----------------------------------------

cf_positive_int(){

    [[ "$1" =~ ^[1-9][0-9]*$ ]]

}

# -----------------------------------------
# Check Linux architecture and KVM access
# -----------------------------------------

cf_host_check(){

    [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || cf_die "Linux x86_64 guest required"

    python3 - <<'PY'
import os, fcntl
fd = os.open("/dev/kvm", os.O_RDWR)
try:
    if fcntl.ioctl(fd, 0xAE00, 0) != 12:
        raise RuntimeError("KVM API version mismatch")
    vm = fcntl.ioctl(fd, 0xAE01, 0)
    os.close(vm)
finally:
    os.close(fd)
print("KVM_CREATE_VM OK")
PY

}

# -----------------------------------------
# Check workspace and temporary storage
# -----------------------------------------

cf_storage_check(){

    cf_positive_int "$CF_MIN_FREE_GIB" || cf_die "Invalid CF_MIN_FREE_GIB"

    python3 - "$CF_WORKSPACE" "$CF_MIN_FREE_GIB" <<'PY'
import pathlib, shutil, sys
for name in (sys.argv[1], "/var/tmp"):
    p = pathlib.Path(name).resolve()
    while not p.exists():
        p = p.parent
    free = shutil.disk_usage(p).free
    print(f"{p}: {free / 2**30:.1f} GiB free")
    if free < int(sys.argv[2]) * 2**30:
        sys.exit("Insufficient free space; check VM filesystem/LVM capacity")
PY

}

# -----------------------------------------
# Read the CVD fleet without holding the start lock
# -----------------------------------------

cf_fleet(){

    timeout 30s "$CF_CVD_BIN" fleet 9>&-

}

export CF_BUILD_ID CF_WORKSPACE CF_HOST_TAR CF_IMAGE_ZIP CF_HOST_SHA256 CF_IMAGE_SHA256
