# Cuttlefish on VMware Fusion — deployment troubleshooting notes

Home Lab v0.3 · 2026-12-23

This is a field note from deploying Google Cuttlefish inside an Ubuntu VM on an Intel Mac. It records failures, diagnostic commands, evidence, and recovery steps rather than a guaranteed installation recipe. It complements the existing [macOS setup](../macos.md), [Linux/KVM checks](../linux-kvm.md), and [hosted emulator CI](../hosted-emulator-ci.md) notes.

Cuttlefish is an additional Android device provider, not a replacement for the SDK Emulator. The goal is eventually to exercise Android Cookbook and Device Test Runner against both providers, including experiments with Fastboot where supported.

## Environment and scope

| Layer | Observed configuration |
| --- | --- |
| Physical host | Intel MacBook Pro, Core i7 (6 physical cores), 32 GB RAM |
| Outer hypervisor | VMware Fusion, nested virtualization |
| Linux guest | Ubuntu x86_64, kernel 7.0.0-56-generic, 4 vCPUs, 7.2 GiB memory visible, no swap |
| VM storage | 50 GiB virtual disk after expansion; root LVM/filesystem approximately 48 GiB |
| Cuttlefish system tooling | `/usr/bin/cvd`, cuttlefish-base and cuttlefish-user packages 1.60.2 |
| CVD VCS / launcher build | `7f5667a6a26c5e76c2814d22f64802beebc3df9f` |
| Android build directory | Build ID `17174557` (historical example, not a supported-version pin) |
| Requested Android guest resources | 2 vCPUs, 4096 MiB RAM |
| ADB | Cuttlefish Common 36.0.0, one observed transport `127.0.0.1:6520` |

~~~text
Intel Mac
  -> VMware Fusion
     -> Ubuntu Linux guest (/dev/kvm, AppArmor, storage)
        -> Cuttlefish host tools (cvd -> assemble_cvd -> run_cvd -> crosvm)
           -> Android guest (ADB, package manager, shell, logcat)
~~~

The commands below run **inside Ubuntu**, unless explicitly identified as macOS/Fusion operations. Paths and identifiers are examples from the incident, with the original home directory generalized.

~~~bash
export CF_HOME="$HOME/home-lab/cuttlefish/instances/17174557"
~~~

Keep the host package and Android image archive from the same AOSP build. See the [official Cuttlefish setup guide](https://source.android.com/docs/devices/cuttlefish/get-started). The CLI layout and flags in this note reflect the observed 1.60.2 deployment; do not assume every release has identical behavior.

## Incident index

| Symptom | Evidence / cause | Outcome |
| --- | --- | --- |
| Root filesystem 100% full | Virtual disk, partition, PV, LV and filesystem sizes differed | Expanded root; 37 GiB available afterward |
| XML parser: Document is empty | Child help stdout was empty | Help-path root cause unresolved; actual create later progressed |
| Missing etc/cvd_config | Assembler tried the user's home rather than the extracted host directory | Explicit host/product environment enabled direct assembler help |
| Invalid geometry magic / sparse conversion failure | super.img could not be converted on one attempt | Re-extraction followed by successful disk assembly; exact cause unproven |
| KVM suspected unavailable | Real KVM_CREATE_VM ioctl succeeded | Basic nested KVM confirmed; not a complete VM capability test |
| VIRTUAL_DEVICE_BOOT_FAILED | Crosvm/minijail namespace error and AppArmor audit denial | Identified host security-policy failure |
| Instance ID collision | Fleet retained three Boot Failed groups | Subsequent attempt showed a single group; exact cleanup commands not recorded |
| adb not found, then offline | Host-package adb existed; CVD was Starting | Tool discovery solved; runtime readiness not proven by these observations alone |

## 1. Storage: expanding the virtual disk is not enough

### Symptom

Before expansion, `df -h /` showed a 9.8 GiB filesystem with zero available space (100% used). After growing the virtual disk to 50 GiB through Fusion, `lsblk` still showed an 18.2 GiB LVM partition and a 10 GiB root LV. The volume group had 8.22 GiB free, which was not yet allocated to the root filesystem.

### Diagnose

~~~bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
df -h /
df -h /var/tmp "$CF_HOME"
sudo pvs
sudo vgs
sudo lvs
~~~

The storage chain was virtual disk -> partition -> physical volume -> volume group -> logical volume -> filesystem. Both image extraction and CVD runtime artifacts under /var/tmp consume space; Android sparse images can expand considerably during assembly.

### Recovery

In VMware Fusion, shut down the VM, open the virtual machine's hard-disk settings, and increase disk capacity (50 GiB in this experiment). Make a backup before changing partition/LVM geometry. The guest-side commands below are an example for the **observed LVM layout only**; check the device names, filesystem and free extents first. Do not run against an unrelated disk.

~~~bash
# Example only: /dev/sda3 is the last partition and the Ubuntu LVM PV.
# Grow only if there is unallocated space after the partition.
sudo growpart /dev/sda 3
sudo pvresize /dev/sda3
sudo lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv

lsblk
sudo pvs
sudo vgs
sudo lvs
df -h /
~~~

These commands illustrate the expansion sequence; the original transcript records the before/after sizes, not the exact partitioning commands. The growpart utility may need to be installed. Allocating 100%FREE consumes all remaining VG extents; leave a reserve instead if other LVs need space. Do not repeat resize commands blindly.

Observed after expansion: /dev/sda3 and the root LV were 48.2 GiB, the root filesystem reported 48 GiB total, 37 GiB available, 21% used.

**Lesson:** preflight should measure free bytes on the actual filesystems used for downloads, extraction and runtime data, not just the configured VMDK size. A full filesystem may cause incomplete artifacts, but it does not prove that a particular file was truncated.

## 2. Help XML: isolate the subprocess before blaming the parser

### Symptom

~~~text
Entity: line 1: parser error : Document is empty
Failed to parse XML memory
~~~

Both `HOME="$CF_HOME" ./bin/launch_cvd --help` and a later `/usr/bin/cvd create --host_path=... --product_path=... --help` failed. CVD's CLI log showed `GetCvdInternalStartFlags -> GetSiblingCommandFlags -> ParseGflagsXmlHelp`, after invoking a child with `-helpxml`.

### Diagnose

~~~bash
cd "$CF_HOME" || exit 1
command -v cvd
cvd version
dpkg -l | grep cuttlefish
ls -l bin/launch_cvd bin/cvd_internal_start bin/assemble_cvd bin/run_cvd
ls -l /usr/lib/cuttlefish-common/bin/cvd_internal_start
readlink -f bin/launch_cvd

# Capture stdout and stderr separately. Preserve the command's exit status.
./bin/cvd_internal_start -helpxml >/tmp/cvd-start.xml 2>/tmp/cvd-start.err
rc=$?
printf 'exit=%s\n' "$rc"
wc -c /tmp/cvd-start.xml
head -n 10 /tmp/cvd-start.xml
cat /tmp/cvd-start.err
~~~

The archived `launch_cvd` was a symlink to `cvd_internal_start`. No `$CF_HOME/bin/cvd` existed, while the installed CLI was `/usr/bin/cvd`. The absence of a local bin/cvd was not evidence of a broken installation. Check symlink resolution and package version rather than copying binaries from arbitrary builds.

Direct local and system launcher help calls produced zero-byte stdout. One direct call exited 255; the CLI's recorded subprocess exited 1. This explains why the XML parser received no document, but does not establish why the launcher failed to produce one.

For this build, direct assembler and run_cvd help later produced XML (see next section), yet the integration-level help path still failed. Actual create subsequently proceeded. Do not make a successful help probe the sole readiness test or treat every nonzero help exit as a runtime failure.

## 3. Environment variables: wrong config root

An intermediate create help failure returned SIGABRT and the CLI log identified the underlying error:

~~~text
assemble_cvd --helpxml returned unexpected response
Could not read from dir "/home/<user>/etc/cvd_config"
~~~

The assembler was looking for configuration under the login home, not the extracted host directory.

~~~bash
printf 'HOME=%s\nCF_HOME=%s\nANDROID_HOST_OUT=%s\nANDROID_PRODUCT_OUT=%s\n' \
  "$HOME" "$CF_HOME" "$ANDROID_HOST_OUT" "$ANDROID_PRODUCT_OUT"

export ANDROID_HOST_OUT="$CF_HOME"
export ANDROID_PRODUCT_OUT="$CF_HOME"
cd "$CF_HOME" || exit 1
ls -ld etc/cvd_config
ls -l android-info.txt

./bin/assemble_cvd --helpxml </dev/null >/tmp/assemble.xml 2>/tmp/assemble.err
printf 'exit=%s\n' "$?"
wc -c /tmp/assemble.xml
head -n 5 /tmp/assemble.xml
cat /tmp/assemble.err

./bin/run_cvd --helpxml >/tmp/run.xml 2>/tmp/run.err
printf 'exit=%s\n' "$?"
wc -c /tmp/run.xml
head -n 5 /tmp/run.xml
cat /tmp/run.err
~~~

Observed after setting the exports: assemble_cvd emitted 60,245 bytes of help XML, with config phone read from android-info.txt; run_cvd emitted 3,799 bytes. Both exited 1 despite useful XML output. The outer `cvd create --help` still failed with empty XML later. Keep the regular login HOME for system CLI use in this workflow; the older launch_cvd invocation sets HOME only for that command.

**Lesson:** configuration is part of the execution environment. Record resolved paths and versions, and distinguish a component diagnostic from a full launch test.

## 4. Image integrity: sparse image conversion failed

### Symptom

An actual create got past CLI flag handling but aborted while the assembler converted super.img:

~~~text
Logical partition metadata has invalid geometry magic signature.
Failed to read sparse file
Unable to convert Android sparse image .../super.img to raw image .../super.img.raw
~~~

The first super.img was listed as 877 MiB, but a file listing does not validate content. After removing and re-extracting the deployment directory, a later create reached run_cvd. The exact cause of the initial failure (truncation, malformed image or other issue) was not established. Earlier disk exhaustion was a plausible contributor, not a confirmed root cause. The geometry message also reappeared on a later attempt that passed assembly, so it is not sufficient by itself to declare failure.

### Validate before re-extracting or launching

The following is a recommended reproducibility check, not a transcript of a completed checksum comparison. Set the archive paths to the files downloaded from the same build.

~~~bash
IMG_ZIP=/absolute/path/to/aosp_cf_x86_64_phone-img-17174557.zip
HOST_TAR=/absolute/path/to/cvd-host_package.tar.gz

unzip -t "$IMG_ZIP"
gzip -t "$HOST_TAR"
tar -tzf "$HOST_TAR" >/dev/null
sha256sum "$IMG_ZIP" "$HOST_TAR"

# Confirm the entry name before using it in unzip -p.
unzip -Z1 "$IMG_ZIP" | grep 'super.img$'
~~~

For an archive whose entry is exactly super.img, compare the original extracted bytes before CVD changes or converts the image. Run in Bash; pipefail makes extraction errors observable.

~~~bash
(
  set -euo pipefail
  archive_sha=$(unzip -p "$IMG_ZIP" super.img | sha256sum | awk '{print $1}')
  extracted_sha=$(sha256sum "$CF_HOME/super.img" | awk '{print $1}')
  printf 'archive entry: %s\nextracted:     %s\n' "$archive_sha" "$extracted_sha"
  test "$archive_sha" = "$extracted_sha"
)
~~~

Check publisher-provided hashes if available from a trusted source. Archive tests verify structural integrity, not authenticity. Matching hashes against the archive entry establish content equality, not that the selected build is correct. Raw and sparse versions of an image normally have different byte hashes; record transformation input/output separately.

If extraction fails, retain the original archives and logs, verify storage and checksums, then extract into a fresh empty directory. Avoid overwriting a live instance or deleting another instance's data.

## 5. Nested KVM: device access is necessary, not sufficient

The Linux guest had /dev/kvm and the user belonged to kvm, cvdnetwork and render groups. A real KVM ioctl was used to rule out a basic nested-virtualization failure.

~~~bash
uname -m
grep -Ec '(vmx|svm)' /proc/cpuinfo
ls -l /dev/kvm
id
test -r /dev/kvm && test -w /dev/kvm && echo 'KVM ACCESS OK'

python3 - <<'PY'
import fcntl
import os

with open("/dev/kvm", "rb+") as kvm:
    print("KVM API Version:", fcntl.ioctl(kvm, 0xAE00, 0))
    vm_fd = fcntl.ioctl(kvm, 0xAE01, 0)
    try:
        print("KVM_CREATE_VM: PASS")
    finally:
        os.close(vm_fd)
PY
~~~

Observed: API version 12; KVM_CREATE_VM passed. If it fails, check Fusion's nested virtualization configuration for the powered-off Intel VM, and Linux device permissions. A passing ioctl does not guarantee that every crosvm, device, graphics or sandbox operation will succeed.

The existing repository's `make kvm-check` additionally depends on SDK Emulator. For a Cuttlefish-only host, the ioctl probe is independent of the Android SDK. See [Linux/KVM](../linux-kvm.md).

## 6. Boot failure: follow launcher logs and kernel audit events

A later create assembled the virtual disks but failed:

~~~text
Failed to read a complete exit code, read 0 bytes only instead of the expected 4
VIRTUAL_DEVICE_BOOT_FAILED
run_cvd returned 10
~~~

The CLI log was insufficient to identify the failing host process. `cvd fleet` reported Boot Failed and provided the instance_dir. Its kernel.log and logcat were empty, while launcher.log was approximately 231 KiB.

~~~bash
cvd fleet
cvd logs

# Replace with the exact instance_dir from the fleet output.
INSTANCE_DIR='/var/tmp/cvd/1000/<run-id>/home/cuttlefish/instances/cvd-3'
~~~

Replace the placeholder above before running it (or assign a quoted actual path). For example, use the directory printed for the failed instance. Read the earliest relevant error, with surrounding context, before cleanup.

~~~bash
ls -lah "$INSTANCE_DIR/logs"
grep -niE 'fatal|error|failed|panic|permission denied|operation not permitted|exited|signal|aborted' \
  "$INSTANCE_DIR/logs/launcher.log" | tail -n 100

sudo journalctl -k -b --no-pager |
  grep -Ei 'apparmor|DENIED|userns|crosvm|minijail' |
  tail -n 80
~~~

### Confirmed host security-policy failure

The relevant launcher and kernel messages were:

~~~text
libminijail: unshare(CLONE_NEWNS) failed: Operation not permitted
crosvm: failed to create a PCI root hub ... Connection reset by peer
apparmor="AUDIT" operation="userns_create" ... target="unprivileged_userns"
apparmor="DENIED" operation="capable" ... comm="crosvm" capname="sys_admin"
~~~

The audit record identified the executable as /usr/lib/cuttlefish-common/bin/crosvm. This is evidence that the sandbox's namespace/capability operation was blocked by AppArmor. The follow-on PCI proxy and connection errors were downstream symptoms.

Inspect the active AppArmor policy and the package's supported configuration:

~~~bash
sudo aa-status
readlink -f /usr/lib/cuttlefish-common/bin/crosvm
dpkg -L cuttlefish-base | grep -Ei 'apparmor|crosvm' || true
dpkg -L cuttlefish-user | grep -Ei 'apparmor|crosvm' || true
~~~

Prefer an official package/profile fix or a reviewed policy scoped to the actual crosvm executable. Unprivileged namespace restrictions are a kernel-hardening mechanism; do not disable AppArmor globally, grant broad capabilities or turn off Cuttlefish sandboxing as a default workaround. See [Ubuntu AppArmor documentation](https://documentation.ubuntu.com/security/security-features/privilege-restriction/apparmor/). Exact profile edits, if any, were not captured in the transcript. The later launch used --enable_sandbox=true and reached Starting; this does not prove which specific policy change fixed the earlier denial.

### Other errors were not established as root causes

- Missing host EGL/GLES and hardware Vulkan: auto graphics selected guest_swiftshader. Software rendering is distinct from CPU virtualization.
- DNS resolution of metadata.google.internal failed on this local VM. It was not shown to cause VM boot failure.
- The attempted --gpu_mode=none / --start_webrtc=false / --console=true launch hit an instance collision before testing those flags. No successful headless comparison was recorded.

## 7. Instance collision: failed resources may outlive the failed command

~~~text
New instance conflicts with existing instance: cvd_3/3 with id 3
~~~

`cvd fleet` listed cvd_1, cvd_2 and cvd_3 as Boot Failed. Next create failed during database registration rather than Android startup.

1. List groups and identify the failed instance and its ownership.
2. Preserve the CLI log, launcher log, assembler log and kernel audit messages before removing anything.
3. Use the installed CVD version's group-scoped stop/remove interface (inspect its help) only on the failed groups that belong to this experiment. Remove deletes instance state; never use a global reset or manually delete the instance database as a first response.
4. Verify the fleet again before retrying creation.

The later fleet listed only cvd_1 in Starting. The exact cleanup commands were not recorded, and these notes do not treat create failure as proof of cleanup.

**Lesson:** distinguish process termination, resource cleanup and database registration. Retrying an uncleaned instance can cause an unrelated collision. This is analogous to [owned CI cleanup](../ci-cleanup.md).

## 8. Launch, ADB and readiness

The later launch command was:

~~~bash
cd "$CF_HOME" || exit 1
export ANDROID_HOST_OUT="$CF_HOME"
export ANDROID_PRODUCT_OUT="$CF_HOME"

/usr/bin/cvd create \
  --host_path="$CF_HOME" \
  --product_path="$CF_HOME" \
  --cpus=2 \
  --memory_mb=4096 \
  --enable_sandbox=true
~~~

Run create only after the previous group has been accounted for. The launcher printed a browser URL on port 8443 and the build ID. Fleet subsequently showed Starting, adb_port 6520 and web_access on localhost:1443. Use the actual fleet data rather than assuming fixed WebRTC or ADB ports. These addresses refer to the Ubuntu guest; access from macOS depends on the VM's network configuration. Remote SSH/WebRTC access was not verified here.

ADB was not on PATH, but the host archive provided a symlink to the system Cuttlefish ADB. Use that executable explicitly rather than installing a second ADB unnecessarily.

~~~bash
ls -l "$CF_HOME/bin/adb"
ADB="$CF_HOME/bin/adb"
"$ADB" version
"$ADB" devices -l
~~~

Observed: Cuttlefish Common ADB 36.0.0, transport 127.0.0.1:6520 offline. Starting and offline are not equivalent to READY, and offline alone does not prove a terminal boot failure.

### Acceptance checks (to run after boot)

Use the serial derived from the current fleet and ADB inventory, not a hardcoded emulator-5554. The example transport below was the one observed in this run. Poll with a finite timeout; if it remains offline, inspect logs before attempting ADB recovery. Restarting the shared ADB server can affect other devices.

~~~bash
SERIAL=127.0.0.1:6520
timeout 300 "$ADB" -s "$SERIAL" wait-for-device
"$ADB" -s "$SERIAL" get-state
"$ADB" -s "$SERIAL" shell getprop sys.boot_completed
"$ADB" -s "$SERIAL" shell getprop ro.build.version.sdk
"$ADB" -s "$SERIAL" shell getprop ro.product.cpu.abilist
"$ADB" -s "$SERIAL" shell getprop ro.build.fingerprint
"$ADB" -s "$SERIAL" shell pm list packages
"$ADB" -s "$SERIAL" shell echo smoke-ok
~~~

Require ADB state device **and** sys.boot_completed=1 before application tests. Poll the boot property separately with a bounded deadline if ADB is ready earlier. The remaining commands check identity, SDK, ABI and runtime services. The last available fleet/ADB evidence in this record is Starting/offline, not completed runtime acceptance. Stop/restart, APK installation, Fastboot visibility and ADB/Fastboot round trips have not been established by this transcript.

## 9. Reproducibility and repository follow-up

The incident demonstrates the difference between checking an environment and reproducing it. Keep the following information in a future environment manifest:

- Host OS/kernel, architecture, outer hypervisor and usable disk/memory.
- CVD package version and VCS commit; Android build ID and source.
- Trusted expected and observed archive SHA-256, extraction verification result, image hashes and any sparse-to-raw transformations.
- Effective launch configuration (CPU, memory, graphics, sandbox policy) and tool versions.
- Provider, instance ID, ADB endpoint, readiness, exit status and diagnostic paths.

Artifact integrity checks compare actual bytes; a semantic fingerprint compares normalized effective configuration; provenance records the actual input versions and origins. Android's ro.build.fingerprint identifies its software build and is not the same as a test configuration fingerprint. Record missing evidence as unknown instead of inventing a hash or verified state. This aligns with Device Test Runner's artifact validation, execution manifest, semantic fingerprint and execution provenance concepts.

Recommended future Android Environment coverage (not implemented by this note):

| Given | Expected validation |
| --- | --- |
| Insufficient real filesystem space | Refuse provisioning before extraction |
| Invalid archive / image hash | Reject the artifact before launch |
| Missing host config or KVM access | Fail preflight with actionable context |
| Existing group/instance ID | Detect collision; preserve unrelated resources |
| Host launch failure | Preserve original failure and scoped diagnostic artifacts |
| ADB offline or boot property unset | Remain not ready; timeout with logs |
| CVD transport uses IP:port | Identify provider from CVD inventory, not serial prefix |
| Multiple providers ready | Require deterministic device selection |

The current [multi-device](../multi-device.md) and [capability](../device-capabilities.md) helpers distinguish emulator-prefixed serials from other transports. A Cuttlefish TCP serial would be treated as physical by current code. Do not assume an IP:port transport is always Cuttlefish either; a real Android device can also use TCP. Provider identity, transport state and workload capabilities are separate concerns.

Keep Cuttlefish-specific provisioning and lifecycle separate from AVD commands, and reuse serial-based ADB readiness/smoke helpers where possible. A future self-hosted CI job can exercise the actual KVM-backed lifecycle; fake-command tests cannot establish nested KVM or AppArmor behavior.

## Related documentation

- [Android Emulator vs VM vs Docker](../android_emulator_vm_docker.md)
- [macOS setup](../macos.md)
- [Linux and KVM](../linux-kvm.md)
- [Hosted emulator CI](../hosted-emulator-ci.md)
- [ADB connection recovery](../adb-connection.md)
- [Runtime validation](../validation.md)
- [Fastboot lifecycle](../adb-fastboot-lifecycle.md)
- [AOSP Cuttlefish get started](https://source.android.com/docs/devices/cuttlefish/get-started)
- [Ubuntu AppArmor documentation](https://documentation.ubuntu.com/security/security-features/privilege-restriction/apparmor/)
