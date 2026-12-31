# Android Environment — cf-0.3 Cuttlefish Deployment

Prerequisites: [cf-0.1 Host Virtualization](cf-0.1-host-virtualization.md) and
[cf-0.2 Nested Virtualization](cf-0.2-nested-virtualization.md).
See the [project roadmap](../../roadmap.md) and [verification results](../testing.md).

## 1. Scope and architecture

Mac Intel -> VMware Fusion -> Ubuntu x86_64 -> KVM -> system cvd -> Cuttlefish Android.
Android Emulator on macOS remains an independent provider. This milestone adds one
Cuttlefish deployment on a dedicated Ubuntu VM. It does not reorganize existing
scripts or rename existing tests. That migration and common provider discovery
belong in v0.5.6 (#51), after cf-0.3.1 (#50) and device lifecycle work.

Layer responsibilities:
- Linux host: KVM, free storage, host packages, groups.
- Provider: AOSP bundle integrity, safe staging, CVD create, actual boot.
- Common: bounded serial-specific ADB readiness.
- Tests: offline fake artifacts / fleet / ADB, explicit real-device smoke.
- Future provisioning: use archive validation ideas but no factory flash here.

Use Bash scripts and Python helpers for structured archive/JSON processing. No
third-party Python dependencies for deployment; Python 3.11+, GNU tar/mv/timeout,
Linux x86_64. Run the pytest suite with `make -f Makefile.cuttlefish cf-test-unit`.
Unit tests do not install packages or touch a real device.

## 2. Prepare the checkout

Run the following deployment steps from the repository root as a regular
Ubuntu user. Use [Makefile.cuttlefish](../../Makefile.cuttlefish) explicitly.
Keep downloads, local pins, extracted files and logs outside Git.

```bash
python3 --version
make -n -f Makefile.cuttlefish cf-install cf-check-host cf-validate cf-create cf-start
```

This preview prints commands without installing or launching anything.
[Configuration defaults](../../config/cuttlefish.env) use
`CF_CVD_BIN=/usr/bin/cvd`, `CF_CVD_PACKAGE_VERSION=1.60.2` and
`CF_MIN_FREE_GIB=20`. Export overrides in the same shell as the Make commands.
Use absolute paths and keep the same workspace and build pins through startup.

## 3. Host Package

The tested historical lab tooling was system cvd 1.60.2, cuttlefish-base
1.60.2 and cuttlefish-user. This lesson defaults to that pin; if the official
APT repository no longer offers that exact version, inspect apt-cache policy
and explicitly choose a matching available version, then revalidate the CLI.
Do not force broken dependencies or copy individual binaries between builds.

```bash
dpkg-query -W cuttlefish-base cuttlefish-user
/usr/bin/cvd version
apt-cache policy cuttlefish-base cuttlefish-user
# If not already installed:
make -f Makefile.cuttlefish cf-install
# If another version is deliberately selected:
# CF_CVD_PACKAGE_VERSION=VERSION make -f Makefile.cuttlefish cf-install
```

The install target explicitly modifies the Ubuntu APT sources, installs the
matching official packages and adds kvm, cvdnetwork, render memberships.
It does not reboot. Reboot/re-login if required; never run the CVD provider
as root. Note that the installed system cvd and the build host archive are
distinct artifacts.

```bash
make -f Makefile.cuttlefish cf-check-host
```
This independent check uses KVM_GET_API_VERSION/KVM_CREATE_VM rather than the
legacy scripts/check_kvm.sh, which requires Android Emulator. It checks both
workspace filesystem and /var/tmp capacity. The default 20 GiB free-space threshold
is a conservative preflight floor, not a proof of sufficient space; monitor
disk use during sparse image assembly. If needed expand VMware disk AND guest
partition/PV/LV/filesystem using the existing troubleshooting note.
On the previous 50 GiB VM, /var/tmp and root share capacity; the floor is
not an additive reservation.

## 4. AOSP Image + host archive

Open https://ci.android.com/ and choose a successful
aosp_cf_x86_64_only_phone-userdebug build. For deployment compatible with
the existing API 36 Emulator select a build known to be API 36. The latest
release branch is not an API 36 guarantee. Record branch, target, build ID,
download links and time; obtain both artifacts from the same build page.

Download:
- cvd-host_package.tar.gz
- aosp_cf_x86_64_phone-img-BUILD_ID.zip (use actual name)

Calculate the hashes below before copying. Keep originals together in a build-specific download directory. From Mac:
```bash
ssh USER@UBUNTU_IP 'mkdir -p ~/home-lab/cuttlefish/downloads/BUILD_ID'
scp ~/Downloads/cvd-host_package.tar.gz ~/Downloads/ACTUAL_IMAGE.zip \
  USER@UBUNTU_IP:~/home-lab/cuttlefish/downloads/BUILD_ID/
```
Replace USER, UBUNTU_IP, BUILD_ID and ACTUAL_IMAGE.zip.

For the transfer baseline, calculate SHA-256 on Mac:
```bash
shasum -a 256 ~/Downloads/cvd-host_package.tar.gz ~/Downloads/ACTUAL_IMAGE.zip
```
Use publisher-trusted SHA-256 when available; otherwise record these
independently computed baseline hashes and compare after copying. A locally
calculated baseline checks transfer integrity, not publisher authenticity
or same-build provenance. The generic host archive name has no build ID:
same-build origin must be checked on the CI artifact page, not inferred from
the hash alone.

On Ubuntu, export the real settings (do not commit local settings):
```bash
export CF_BUILD_ID=17174557  # historical example, replace as needed
export CF_WORKSPACE="$HOME/home-lab/cuttlefish"
export CF_HOST_TAR="$CF_WORKSPACE/downloads/$CF_BUILD_ID/cvd-host_package.tar.gz"
export CF_IMAGE_ZIP="$CF_WORKSPACE/downloads/$CF_BUILD_ID/aosp_cf_x86_64_phone-img-$CF_BUILD_ID.zip"
export CF_HOST_SHA256=REPLACE_WITH_64_HEX_DIGITS
export CF_IMAGE_SHA256=REPLACE_WITH_64_HEX_DIGITS
export CF_EXPECTED_SDK=36
export CF_CPUS=2
export CF_MEMORY_MB=4096
export CF_GPU_MODE=auto
export CF_BOOT_TIMEOUT=300
export CF_CREATE_TIMEOUT=600
```

```bash
make -f Makefile.cuttlefish cf-validate
make -f Makefile.cuttlefish cf-create
```
Validate: SHA-256 pins, target filename/build ID, TAR listing, ZIP CRC, required
boot/super/userdata images, individual image digests, host entries for bin/assemble_cvd, bin/run_cvd and bin/adb.
Create: repeat validation as a non-root user after the storage check, then stage the two trusted archives in a fresh temporary directory, verify
extracted hashes and executable tools, then publish without overwriting an
existing build directory at `$CF_WORKSPACE/instances/$CF_BUILD_ID`. Only cf-start invokes cvd create. The deployment marker .cf-deployment.json is a
local manifest (not a signature). It records the selected build ID and hashes.
This checks image bytes, not liblp geometry or runtime compatibility. Sparse
conversion and Android boot are separate gates. Never feed untrusted archives
to this workflow: Google host bundles may contain system utility symlinks; the
checks are not a general-purpose adversarial archive sandbox.

If there is an existing manual deployment directory, use another CF_WORKSPACE
(and change the download path if needed) instead of removing or overwriting it.
After a CVD launch changes image content, don't pretend the mutated deployment
is an original stage; preserve it for inspection and stage again in a fresh
workspace if necessary. cf-0.4 will own lifecycle/idempotent reuse.

## 5. Boot

The lab recorded empty XML from the launch_cvd help probe.
The provider uses the system cvd entry point, explicit host/product paths,
ANDROID_HOST_OUT, ANDROID_PRODUCT_OUT and normal login HOME, reflecting the
historical 1.60.2 workaround. It does not require bin/cvd or a successful
--helpxml probe. The optional GPU setting is auto by default because the
historical environment selected guest_swiftshader; use an explicit supported
GPU mode only if needed and check logs.

```bash
/usr/bin/cvd fleet
make -f Makefile.cuttlefish cf-start
```

Preflight -> verify staged image hashes -> fleet must be empty -> bounded
cvd create -> fleet must report exactly one group and one instance -> derive
127.0.0.1:ADB_PORT -> explicit ADB connect -> bounded get-state/getprop -> SDK
check -> Package Manager readiness -> fingerprint and ABI logs.

No automatic retry, global reset, remove or ADB server restart. Existing CVD
groups (including failed/stopped groups) deliberately block a new create.
The provider serializes starts in one workspace; do not concurrently run
manual cvd operations or start from a second workspace. CLI timeouts do not
guarantee daemon termination; inspect fleet and logs. To clean up, inspect
`cvd fleet` and use the installed version's group-scoped commands against
only your owned instance. Managed cleanup is planned.

Expected readiness, not a promise of actual results:
```text
READY serial=127.0.0.1:6520 sdk=36
Cuttlefish deployment ready. Evidence: .../artifacts/boot-...
```
The port is derived from fleet; it need not be 6520. If the downloaded
build SDK differs, the boot check fails after launch. Use an intentionally
selected SDK override only for an exploratory run; do not mix baselines.

The launcher sets `--enable_sandbox=true`. A failed ADB connect is tolerated
until the readiness probe runs. It polls for `device` and `sys.boot_completed=1`,
then checks the SDK and `pm path android` once. A mismatched SDK or missing
`package:` prefix fails immediately. Check stderr as well as boot.log.
Startup writes fingerprint and ABI files. The integration test also checks
that both values are nonempty.

## 6. Tests

Install the project development dependencies, including pytest, before running
`tests/unit/test_cuttlefish_deployment.py` and `tests/integration/test_cuttlefish_deployment.py`.

```bash
make -f Makefile.cuttlefish cf-test-unit
# Existing repo regression (after installing repo dev dependencies):
make test-unit
# Real-device opt-in: after cf-start succeeds, no flashing or reboot
export CF_RUN_INTEGRATION=1
export CF_ADB_BIN="$CF_WORKSPACE/instances/$CF_BUILD_ID/bin/adb"
make -f Makefile.cuttlefish cf-test-integration
```

Unit tests use synthetic archives, fake ADB and fleet payloads. Integration
test reads an actual single-instance fleet and the selected device's build
properties. The current implementation targets the observed JSON shape
(groups[].instances[].adb_port); unrecognized schema fails closed. The
integration test is skipped when CF_RUN_INTEGRATION is unset, so ordinary
pytest collection does not contact a lab.

Acceptance criteria (some require a real host, see [test limits](../testing.md))
- Given matching build-scoped archives and expected hashes, when validate then pass.
- Given corrupted or wrong-build input, when validate then fail before publishing.
- Given original extraction, when stage then record archive and image hashes.
- Given duplicate deployment directory, when stage then fail without overwriting.
- Given existing groups, when start then reject ambiguous ownership.
- Given ADB is online but boot_completed=0, when polling then time out (not READY).
- Given boot completed but SDK mismatched, when validating then fail.
- Given SDK and PM verified on selected device, then READY.
- Given prior failed instance, preserve logs and inspect before retrying.

## 7. Troubleshooting and evidence

See the [VMware troubleshooting note](cuttlefish-vmware-troubleshooting.md).
- KVM ioctl fails: inspect Fusion nested virtualization, /dev/kvm and groups.
- Empty XML: check installed package and host paths, not arbitrary replacement.
- super.img geometry errors: CRC and SHA checks, disk free and extraction.
  Geometry log alone is not conclusive; use terminal launch status.
- run_cvd failure: cvd fleet provides instance_dir; inspect logs/launcher.log,
  logs/kernel.log and logs/logcat.
- metadata.google.internal resolution: cloud probe isn't sufficient to
  diagnose a local boot failure. Inspect terminal status first.
- offline: wait separately for ADB and sys.boot_completed; inspect logs.
- Missing host archive bin/adb symlink target: verify installed dependencies.
- Existing CVD groups: stop/remove only your experiment's group deliberately.

Artifacts: .cf-deployment.json and artifacts/boot-*/fleet-before.json,
create.log, fleet-after.json, adb-connect.log, boot.log, fingerprint.txt, abi.txt.
Failed launches preserve available logs. These artifacts are inputs for
future Android Environment manifest / DTR Execution Provenance.

## 8. Next steps and limitations

cf-0.3.1 (#50): lifecycle and remote connectivity validation.
cf-0.4: device management (start/stop/status/reset).
cf-0.6: remote access (current issue label).
v0.5.6 (#51): actual integration with existing ADB connection state, discovery,
capabilities, Fastboot lifecycle, common test interface. Current inventory
and capabilities classify any non emulator-* as physical, so do not rely on
them to identify Cuttlefish yet; derive provider identity from fleet and
explicit serial mapping. Keep emulator behavior backward compatible.
v0.6.0 (#23): provisioning foundation (no flashing).
v0.6.1 (#35): factory image inspection and validation (different artifact contract).

Not yet implemented: generalized provider dispatch, full managed stop/remove,
Fastboot, flashing, SSH/WebRTC remote access, multi-instance scheduling,
automated AOSP download, verified real boot on the user's Fusion VM.
Source references:
- https://github.com/google/android-cuttlefish
- https://source.android.com/docs/devices/cuttlefish/get-started
- https://ci.android.com/
