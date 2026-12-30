#!/usr/bin/env bash

set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/../lib/cuttlefish.sh"

cf_host_check

cf_storage_check

for group in kvm cvdnetwork render; done

    if ! id -nG | tr ' ' '\n' | grep -Fx "$group" >/dev/null; then

        cf_die "Missing active $group membership; install packages and re-login"
    
    fi

done

[[ -x "$CF_CVD_BIN" ]] || cf_die "System cvd missing"

"$CF_CVD_BIN" version