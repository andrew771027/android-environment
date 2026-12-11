# Validate the environment

Use these checks at different stages of Android Environment setup.

| Command | Checks | Requires a running emulator? |
| --- | --- | --- |
| `make doctor` | Tool availability, SDK environment variable, AVD and device lists | No |
| `make validate` | Host mapping, SDK directory, tool commands, package IDs, and AVD existence | No |
| `make acceleration-check` | macOS emulator acceleration, or Linux x86_64/KVM checks | No |
| `make validate-build-tools` | Java availability, versioned Build Tools directory, executable `aapt2`/`apksigner`/`zipalign` | No |
| `make kvm-check` | Linux x86_64, KVM device access, emulator acceleration | No |
| `make emulator-wait` | Boot completion of the first online emulator | Yes |
| `make headless-status` | ADB visibility, readiness, and AVD identity at `emulator-5554`; fails if device listing fails | No; reports absence |

## Inspect an incomplete setup

```bash
make doctor
```

The doctor prints whether `java`, `sdkmanager`, `avdmanager`, `adb`, `fastboot`, and `emulator` are on `PATH`. It also prints `ANDROID_HOME`, available AVDs, and connected devices. Missing tools do not cause the doctor to fail; use it for diagnosis rather than as an automation gate.

## Validate provisioning

```bash
make validate
```

The validator checks the SDK directory, supported host mapping, six tool commands, four SDK package IDs, and the configured AVD name. The packages are Platform Tools, Emulator, `ANDROID_PLATFORM`, and the selected system image.

On normal completion, it prints `PASS=<count>` and `FAIL=<count>`. A failed check causes exit status 1. If `sdkmanager` is missing, validation exits early without the final counts.

The validator prints connected devices for information. An empty device list is not a provisioning failure. It does not compare package revisions, inspect an existing AVD's image configuration, test acceleration, or confirm Android boot completion.

## Fix a provisioning failure

| Failure | Action |
| --- | --- |
| Unsupported host | Check [architecture detection](./architecture_detection.md) |
| SDK directory missing | Correct `ANDROID_HOME` and install Command-Line Tools |
| Tool missing | Check the tool's installation and `PATH` |
| Package missing | Run `make install-sdk` |
| AVD missing | Run `make create-avd` |

All commands found on `PATH` should belong to the SDK selected by `ANDROID_HOME`; validation does not enforce that relationship.

## Validate optional build tools

```bash
make install-build-tools
make validate-build-tools
```

This separate validator checks the configured Build Tools version (36.0.0 by default). Java is checked only for command availability; the three binaries are checked for executable permission, not run. `d8`, tool versions, Gradle/AGP compatibility, and actual APK builds are not validated. A successful result is an installation check, not proof that an application builds. See [Build Tools](./build-tools.md).

## Check runtime readiness

Start using the [desktop](./emulator.md) or [headless](./headless.md) workflow. After successful boot, inspect the target device:

```bash
adb devices
adb -s emulator-5554 shell getprop sys.boot_completed
adb -s emulator-5554 shell getprop ro.build.version.sdk
```

Replace the serial if the desktop workflow selected a different emulator. Expected values are `1` for boot completion and `36` for API level.

A status query may exit successfully while reporting stopped or booting. Use the start command's readiness result, or `make emulator-wait` for the desktop workflow, when a step must wait for Android.

The current tests do not exercise the provisioning validator end to end. See [test coverage](./testing.md).

## Check physical hardware

Use `make physical-device-check SERIAL=ABC123` for ADB authorization and `make physical-device-facts SERIAL=ABC123` to print properties. These checks do not require an emulator. In a supported Fastboot mode, use `make fastboot-check SERIAL=ABC123` separately. See [physical devices](./physical-device.md) and [Fastboot](./fastboot.md) for visibility checks, or [ADB ↔ Fastboot lifecycle](./adb-fastboot-lifecycle.md) to verify a mode transition.

## Check host USB visibility

On Linux, run `make usb-diagnostics` to list USB devices and check `plugdev` membership and Android-related udev rule filenames. On macOS, run `system_profiler SPUSBDataType` for the USB listing. The Make target on macOS checks only whether `system_profiler` is available.

Compare the host USB listing with `adb devices`, then run `make adb-connection SERIAL=ABC123` for the affected transport. See [USB diagnostics](./usb-diagnostics.md) and [ADB connection and recovery](./adb-connection.md).
