#!/usr/bin/env bash

set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/../../lib/cuttlefish.sh"

[[ "${1:-}" == --apply && $# == 1 ]] || cf_die "Explicit install: bash $0 --apply"

[[ "$(id -u)" != 0 ]] || cf_die "Run as normal user (script uses sudo)"

[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || cf_die "Linux x86_64 guest required"

[[ "$CF_CVD_PACKAGE_VERSION" =~ ^[0-9][A-Za-z0-9.+:~_-]*$ ]] || cf_die "Invalid package version"

sudo apt-get update

sudo apt-get install -y curl ca-certificates python3 tar unzip util-linux

sudo curl -fsSL https://us-apt.pkg.dev/doc/repo-signing-key.gpg \
    -o /usr/share/keyrings/cuttlefish-artifact-registry.asc

sudo chmod a+r /usr/share/keyrings/cuttlefish-artifact-registry.asc

printf '%s\n' 'deb [signed-by=/usr/share/keyrings/cuttlefish-artifact-registry.asc] https://us-apt.pkg.dev/projects/android-cuttlefish-artifacts android-cuttlefish main' \
    | sudo tee /etc/apt/sources.list.d/cuttlefish.list >/dev/null

sudo apt-get update

apt-cache policy cuttlefish-base cuttlefish-user

sudo apt-get install -y "cuttlefish-base=$CF_CVD_PACKAGE_VERSION" "cuttlefish-user=$CF_CVD_PACKAGE_VERSION"

sudo usermod -aG kvm,cvdnetwork,render "$(id -un)"

dpkg-query -W cuttlefish-base cuttlefish-user

echo "Reboot or re-login, then run host preflight. No automatic reboot."
