# cf-0.2 Nested Virtualization

Start with the [Ubuntu VM](cf-0.1-host-virtualization.md) powered off. In Fusion's processor settings, enable nested virtualization so the guest can use Intel hardware virtualization. Start Ubuntu and log in as the account that will run CVD.

## Check the Linux guest

```bash
uname -sm
lscpu | grep -Ei 'virtualization|hypervisor'
grep -m1 -w vmx /proc/cpuinfo
ls -l /dev/kvm
id -nG
```

If the Intel guest lacks `vmx`, recheck the powered-off VM settings. If the flag is visible but the device is absent, inspect `lsmod | grep kvm` and kernel messages for KVM initialization errors. For permission errors, compare device ownership with active groups. If needed, complete the [host package installation](cf-0.3-deployment.md#3-host-package) and log in again.

## Prove the user can create a VM

Run the same [host helper](../../scripts/lib/cuttlefish.sh) used by deployment from the repository root, without sudo.

```bash
bash -e -c 'source scripts/lib/cuttlefish.sh && cf_host_check'
```

The helper checks Linux x86_64, opens `/dev/kvm` read/write, requires API version 12 and calls `KVM_CREATE_VM`. It closes the VM descriptor immediately. Save the exit status and `KVM_CREATE_VM OK` output. The SDK Emulator is unnecessary for this probe.

## Hand off to deployment

After package installation and a fresh login, run the full preflight.

```bash
make -f Makefile.cuttlefish cf-check-host
```

If the isolated probe passed, check the reported free space, active `kvm`, `cvdnetwork` and `render` memberships, and the configured CVD binary and version. The full check runs `cvd version` without comparing it to the install pin.

The [historical probe](cuttlefish-vmware-troubleshooting.md#5-nested-kvm-device-access-is-necessary-not-sufficient) passed even though later launcher steps encountered security policy errors. Confirm sandbox behavior and Android readiness separately in [cf-0.3 Deployment](cf-0.3-deployment.md).
