# cf-0.1 Host Virtualization

Prepare the Ubuntu VM that will run Cuttlefish. The [recorded lab](cuttlefish-vmware-troubleshooting.md) used an Intel Mac with 6 physical cores and 32 GB RAM. Fusion runs Ubuntu, which later hosts Android through KVM. The macOS SDK Emulator runs separately.

## Create the outer VM

1. In VMware Fusion on the Intel Mac, create a Linux VM using an Ubuntu x86_64 installation image. The deployment scripts reject Linux arm64 and macOS.
2. As a starting point, allocate 4 vCPUs and 8 GiB RAM. The lab saw 7.2 GiB inside Ubuntu. Leave room for Ubuntu alongside the Android defaults of 2 vCPUs and 4096 MiB.
3. Size the disk for Ubuntu, both downloads, extracted images and temporary assembly files. The lab expanded to 50 GiB. Actual space needs depend on the build.
4. Install Ubuntu with a regular user who can use sudo for package installation. Boot from the installed disk, confirm network access and copy the repository to the guest. If using SCP for downloads, confirm SSH access from the Mac first.

## Record the guest baseline

Run in Ubuntu from the repository root.

```bash
uname -sm
nproc
free -h
lsblk -f
df -h "$HOME" /var/tmp
id
python3 --version
make --version
test -f Makefile.cuttlefish && echo "Provider checkout found"
```

Expect `Linux x86_64`, Python 3.11+ and Make. Record the VM settings and command output. Check the filesystem containing the intended workspace if it is outside the home directory. The default preflight requires 20 GiB free on each checked filesystem. Two paths on one filesystem share the same space.

If Fusion shows a larger disk than Ubuntu can use, compare the disk, partition and mounted filesystem sizes. Follow the [storage diagnosis](cuttlefish-vmware-troubleshooting.md#1-storage-expanding-the-virtual-disk-is-not-enough) for the actual layout before changing partitions.

Once Ubuntu boots reliably and has sufficient space, shut it down fully for [cf-0.2 Nested Virtualization](cf-0.2-nested-virtualization.md).
