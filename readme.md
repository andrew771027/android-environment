# Android Environment

Choose a provider for Android Cookbook and run its commands from the repository root. Android Studio is optional.

| Provider | Environment | Makefile |
| --- | --- | --- |
| [Emulator](#emulator) | Desktop or headless Android Virtual Device | [Makefile](./Makefile) |
| [Cuttlefish](#cuttlefish) | Ubuntu x86_64 with KVM | [Makefile.cuttlefish](./Makefile.cuttlefish) |
| [Physical device](#physical-device) | USB-connected Android device | [Makefile](./Makefile) |

See [Shared ADB commands](#shared-adb-commands), [Tests](#tests) and the [roadmap](./roadmap.md).

## Emulator

### SDK target

| Component | Baseline |
| --- | --- |
| Android | Android 16 / API 36 |
| SDK Platform | `platforms;android-36` |
| System image | `google_apis`, with the ABI selected from the host architecture |
| AVD | `cookbook_pixel_api_36`, using the `pixel_7` profile |
| Command-Line Tools download | 22.0 / build 15859902 |
| Java | JDK 17 recommended; the application's Gradle/AGP requirements still apply |
| Optional Build Tools | `build-tools;36.0.0` |

Package IDs and API level are specified, but SDK package revisions are not locked. See [setup](./docs/setup.md) for the exact image packages and download instructions.

### Get started

Install the prerequisites and Command-Line Tools using the [macOS guide](./docs/macos.md) or [Linux guide](./docs/linux.md). Run the following from the repository root:

```bash
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"

make bootstrap
make install-sdk
make create-avd
make validate
```

`bootstrap` checks Java and unzip and creates the SDK directory. It does not install the prerequisites.

If you will build APKs, also run:

```bash
make install-build-tools
make validate-build-tools
```

Build Tools are optional and are not installed by `make install-sdk`. Validation checks Java availability, the versioned directory, and executable `aapt2`, `apksigner`, and `zipalign`; it does not run a Gradle build. See [Build Tools](./docs/build-tools.md).

For a desktop session:

```bash
make emulator-start
make emulator-status
```

For macOS or a Linux x86_64 host with KVM, without an emulator window:

```bash
make headless-start
make headless-status
```

Headless start calls `scripts/check_acceleration.sh`: macOS checks `emulator -accel-check`, while Linux delegates to the KVM check. It refuses to launch while any emulator is listed by ADB. It uses port `5554` and serial `emulator-5554`. See [headless operation](./docs/headless.md) for logs, readiness checks, and shutdown behavior.

After either start command succeeds, check the device:

```bash
adb devices
adb shell getprop ro.build.version.sdk
```

The SDK property should report `36`. Use `adb -s SERIAL` when more than one device is connected.

### Emulator commands

| Command | Action |
| --- | --- |
| `make bootstrap` | Check Java and unzip; create the SDK directory |
| `make install-sdk` | Install missing SDK packages and the host-specific system image |
| `make install-build-tools` | Install the configured Build Tools package if its directory is absent |
| `make validate-build-tools` | Check Java, the Build Tools directory, and three executable tools |
| `make create-avd` | Create the configured AVD if its name is not already listed |
| `make validate` | Check tools, package IDs, host mapping, and AVD existence |
| `make doctor` | Print tool, AVD, and device information |
| `make acceleration-check` | Check macOS emulator acceleration or delegate to Linux/KVM checks |
| `make kvm-check` | Check Linux x86_64, KVM access, and emulator acceleration |
| `make emulator-start` | Launch the configured AVD or reuse the first online emulator; wait for boot |
| `make emulator-wait` | Wait for the first online emulator to finish booting |
| `make emulator-status` | Report `STOPPED`, `BOOTING`, or `READY` |
| `make emulator-stop` | Send shutdown to the first online emulator and wait until none are online |
| `make emulator-reset` | Wipe the configured AVD's user data and start it |
| `make headless-start` | Launch on port 5554; wait for boot and verify the AVD name |
| `make headless-status` | Report state and ready AVD identity at `emulator-5554`; fail if ADB listing fails |
| `make headless-stop` | Check readiness and AVD identity; request ADB shutdown, then use the recorded PID as fallback |
| `make smoke` | Check six runtime capabilities at `emulator-5554`; does not start or stop it |
| `make headless-smoke` | Run headless start, then smoke; leaves the emulator running |
| `make hosted-ci-check` | Hosted preflight entry point; currently has known implementation defects; see the hosted CI guide |
| `make hosted-emulator-ci` | Start, run smoke, and clean up this run’s emulator; refuses existing emulators |
| `make clean` | Delete the configured AVD; does not stop it first |

Desktop lifecycle commands select the first online emulator without checking its AVD name. Use them with one emulator at a time. `emulator-reset` removes installed apps and user settings; `clean` deletes the AVD.

For a complete start, smoke, and cleanup cycle, begin with no emulator running:

```bash
make hosted-emulator-ci
```

Use `make smoke` to test an existing emulator. If CI startup reports `An emulator already exists`, it exits 1 and skips stopping that emulator. Cleanup success does not erase the startup failure. See [CI and cleanup](./docs/ci-cleanup.md) for exit codes and PID files.

### Emulator configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `ANDROID_HOME` | `$HOME/Android/Sdk` | SDK root; preserves the caller's value |
| `ANDROID_API_LEVEL` | `36` | API used to derive platform, system image, and AVD name |
| `ANDROID_BUILD_TOOLS_VERSION` | `36.0.0` | Optional Build Tools package and directory |
| `SYSTEM_IMAGE_FLAVOR` | `google_apis` | System-image flavor |
| `AVD_NAME` | `cookbook_pixel_api_36` | AVD to create, launch, reset, or delete |
| `AVD_DEVICE` | `pixel_7` | Hardware profile for AVD creation |
| `EMULATOR_BOOT_TIMEOUT_SECONDS` | `180` | Boot polling wait budget |
| `EMULATOR_BOOT_POLL_INTERVAL_SECONDS` | `2` | Delay between readiness checks |
| `EMULATOR_NO_GPU_ACCERLATION` | `true` | Add `-gpu software` for a new desktop start; spelling matches source |
| `EMULATOR_NO_SNAPSHOT_LOAD` | `true` | Start with `-no-snapshot-load` |
| `EMULATOR_NO_BOOT_ANIMATION` | `true` | Disable the boot animation with `-no-boot-anim` |

Edit `config/android.env` to change defaults other than `ANDROID_HOME`; these assignments overwrite caller-provided values when sourced. Reset always uses both launch flags regardless of these toggles. When changing the API level, also update `config/packages.txt`; custom AVD names require updating the hardcoded integration-test expectation.

## Cuttlefish

### Ubuntu reference environment

The following versions were reported on the Ubuntu host. The Android image build ID is separate from the host package version.

| Component | Reference value |
| --- | --- |
| `cuttlefish-base` | `1.60.2` |
| `cuttlefish-user` | `1.60.2` |
| `/usr/bin/cvd` | `1.60.2` |
| `cvd` VCS revision | `7f5667a6a26c5e76c2814d22f64802beebc3df9f` |
| Android build ID | `17174557` |

### Install and check the host

Follow the [Cuttlefish guides](docs/cuttlefish/README.md) for Intel Mac / Fusion setup, nested KVM and deployment. Run the separate Makefile as a regular Ubuntu x86_64 user with Python 3.11+, Make and GNU utilities. The installer uses sudo to configure APT, install matching packages and update groups. Log in again before checking the host.

```bash
make -f Makefile.cuttlefish cf-install
# After a fresh login, return to the repository root.
make -f Makefile.cuttlefish cf-check-host
dpkg-query -W cuttlefish-base cuttlefish-user
/usr/bin/cvd version
```

### Prepare and start an instance

Allow at least 20 GiB free on both the workspace filesystem and `/var/tmp`. Use the [deployment guide](./docs/cuttlefish/cf-0.3-deployment.md) to obtain both archives for the same build. Replace the two SHA-256 placeholders with the expected checksums before running validation.

```bash
export CF_BUILD_ID=17174557
export CF_WORKSPACE="$HOME/home-lab/cuttlefish"
export CF_HOST_TAR="$CF_WORKSPACE/downloads/$CF_BUILD_ID/cvd-host_package.tar.gz"
export CF_IMAGE_ZIP="$CF_WORKSPACE/downloads/$CF_BUILD_ID/aosp_cf_x86_64_only_phone-img-$CF_BUILD_ID.zip"
export CF_HOST_SHA256=REPLACE_WITH_64_HEX_DIGITS
export CF_IMAGE_SHA256=REPLACE_WITH_64_HEX_DIGITS
```

Run each step after the previous one succeeds. `cf-create` stages the archives. `cf-start` requires an empty fleet, so inspect existing groups before retrying.

```bash
make -f Makefile.cuttlefish cf-validate
make -f Makefile.cuttlefish cf-create
make -f Makefile.cuttlefish cf-start
```

Defaults request one instance with 2 CPUs, 4096 MiB RAM, automatic GPU selection and SDK 36.

### Test commands

Both targets run the full matching test suite across providers. See [Tests](#tests) for prerequisites and how to enable the Cuttlefish integration case.

```bash
make -f Makefile.cuttlefish cf-test-unit
make -f Makefile.cuttlefish cf-test-integration
```

## Physical device

### Connect a physical device

Install SDK Platform Tools and put `adb` and `fastboot` on `PATH`. Enable USB debugging, connect the phone, unlock it, and accept the RSA debugging prompt. Leave `DEVICE_SERIAL` unset to select the only authorized physical device automatically.

```bash
make physical-device-check SERIAL=
make physical-device-facts SERIAL=
```

With multiple authorized devices, select one explicitly:

```bash
make physical-device-check SERIAL=ABC123
make physical-device-facts SERIAL=ABC123
```

After manually entering a supported Fastboot mode, use `make fastboot-check SERIAL=ABC123`. This only checks visibility; it does not reboot, unlock, or flash the device. See [physical devices](./docs/physical-device.md) and [Fastboot](./docs/fastboot.md).

If the device is missing from the ADB list, run `make usb-diagnostics` on Linux to check host USB visibility, group membership, and udev rule filenames. On macOS, the target checks whether `system_profiler` is available. See [USB diagnostics](./docs/usb-diagnostics.md) for the manual macOS listing command.

### Switch between Android and Fastboot

With a supported physical device authorized in ADB, run `make bootloader-cycle SERIAL=ABC123` to enter bootloader Fastboot and return to ADB. Use the same serial in both modes. The default waits are 30 seconds for Fastboot and 60 seconds for ADB. Returning successfully confirms ADB transport readiness. See [ADB ↔ Fastboot lifecycle](./docs/adb-fastboot-lifecycle.md).

### Physical device commands

| Command | Action |
| --- | --- |
| `make physical-device-check SERIAL=ABC123` | Check the selected ADB transport is authorized |
| `make physical-device-facts SERIAL=ABC123` | Print identity, Android version, SDK, and build fingerprint |
| `make fastboot-check SERIAL=` or `make fastboot-check SERIAL=ABC123` | List Fastboot serials or require a selected serial |
| `make bootloader-enter SERIAL=ABC123` | Reboot from ADB into the bootloader and wait for the serial in Fastboot |
| `make bootloader-exit SERIAL=ABC123` | Reboot from Fastboot and wait for the serial in ADB state `device` |
| `make bootloader-cycle SERIAL=ABC123` | Run both transitions in sequence for the same serial |
| `make usb-diagnostics` | List USB devices and report group and rule checks on Linux, or check for `system_profiler` on macOS |

## Shared ADB commands

Run `make device-inventory` to list ADB serials, types, and states. Use `make device-select SERIAL=ABC123` to confirm a specific target, or `env -u DEVICE_SERIAL make device-select SERIAL=` to select the only ready target. Pass the serial to subsequent commands, for example `adb -s ABC123 shell`. If selection exits 141, use the serial from the inventory directly. [Multi-device selection](./docs/multi-device.md)

Check a specific ADB transport with `make adb-connection SERIAL=ABC123` and try `make adb-recover SERIAL=ABC123` if it is offline. Recovery may restart the shared ADB server. See [ADB connection and recovery](./docs/adb-connection.md).

| Command | Action |
| --- | --- |
| `make` | Run the default target, `adb-connection`, for `emulator-5554` unless `SERIAL` is set |
| `make device-inventory` | List local ADB serials, types, and states |
| `make device-select SERIAL=ABC123` | Check that the requested serial is ready and print its details |
| `make adb-connection SERIAL=ABC123` | Report the ADB state for a serial |
| `make adb-recover SERIAL=ABC123` | Attempt transport recovery for a serial |
| `make adb-server-restart` | Restart the shared ADB server |
| `make devices` | Run `adb devices` |
| `make shell` | Run `adb shell` |

## Tests

Use Python 3.11 or later and the pytest range declared in [pyproject.toml](./pyproject.toml).

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install 'pytest>=9.1.1,<10.0.0'
make test-unit
```

The project configures pytest to import both same-named Cuttlefish test files. Pytest collects 187 unit cases and 3 integration cases. The Cuttlefish integration case skips unless `CF_RUN_INTEGRATION=1` and requires `CF_ADB_BIN` when enabled. Unit cases use fake SDK commands and temporary host processes; they do not start an Android emulator. Process management cases need permission to inspect and signal their own test processes. The two emulator tests require the baseline AVD and a booted emulator. If no emulator is running, use `make headless-start` first and `make headless-stop` after testing to stop the instance you started.

```bash
make test-integration
```

See [testing](./docs/testing.md) for verification results and coverage limits. The two emulator integration tests check AVD listing and boot completion, not APK builds or the complete emulator start/stop lifecycle.

## Documentation

| Task | Guide |
| --- | --- |
| Install the environment | [Setup](./docs/setup.md), [macOS](./docs/macos.md), [Linux](./docs/linux.md) |
| Configure paths and defaults | [Configuration](./docs/configuration.md) |
| Understand host-to-image selection | [Architecture detection](./docs/architecture_detection.md) |
| Diagnose provisioning | [Validation](./docs/validation.md) |
| Run a desktop emulator | [Emulator guide](./docs/emulator.md) |
| Inspect desktop lifecycle behavior | [Lifecycle reference](./docs/emulator-lifecycle.md) |
| Check Linux acceleration | [Linux and KVM](./docs/linux-kvm.md) |
| Run without a window | [Headless emulator](./docs/headless.md), [macOS headless](./docs/macos-headless.md) |
| Prepare APK build tools | [Build Tools](./docs/build-tools.md) |
| Understand Gradle and APK builds | [Gradle APK lifecycle](./docs/gradle-apk-lifecycle.md) |
| Check emulator runtime | [Smoke test](./docs/smoke-test.md) |
| List and select ADB targets | [Multi-device selection](./docs/multi-device.md) |
| Check and recover ADB connections | [ADB connection and recovery](./docs/adb-connection.md) |
| Diagnose host USB visibility | [USB diagnostics](./docs/usb-diagnostics.md) |
| Connect physical hardware | [Physical devices](./docs/physical-device.md), [Fastboot](./docs/fastboot.md) |
| Switch between ADB and Fastboot | [ADB ↔ Fastboot lifecycle](./docs/adb-fastboot-lifecycle.md) |
| Run tests | [Testing](./docs/testing.md) |
| Run CI smoke and understand cleanup | [CI and cleanup](./docs/ci-cleanup.md) |
| Run a hosted emulator | [GitHub hosted emulator CI](./docs/hosted-emulator-ci.md) |
| Troubleshoot Cuttlefish on Intel macOS / VMware Fusion | [Cuttlefish deployment field note](./docs/cuttlefish/cuttlefish-vmware-troubleshooting.md) |
| Understand the tools | [Android ecosystem](./docs/android_ecosystem.md) |
| Understand virtualization | [Emulator, VM, and Docker](./docs/android_emulator_vm_docker.md) |

Defaults are in [config/android.env](./config/android.env); runtime package IDs are in [config/packages.txt](./config/packages.txt). `config/build-packages.txt` lists the baseline Build Tools package as a reference; current scripts derive it from `ANDROID_BUILD_TOOLS_VERSION` and do not read that file. Separate [unit](./.github/workflows/ci.yml) and [hosted emulator](./.github/workflows/hosted-emulator.yml) workflows are configured. Their successful remote execution must be confirmed from GitHub Actions logs.
