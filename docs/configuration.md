# Configuration

Android Environment reads defaults from [config/android.env](../config/android.env) and package IDs from [config/packages.txt](../config/packages.txt).

## SDK and AVD defaults

| Variable | Default | Used for |
| --- | --- | --- |
| `ANDROID_HOME` | `$HOME/Android/Sdk` | SDK root; preserves a value supplied by the caller |
| `ANDROID_API_LEVEL` | `36` | Platform, system-image, and AVD-name construction |
| `ANDROID_PLATFORM` | `platforms;android-36` | SDK Platform package |
| `SYSTEM_IMAGE_FLAVOR` | `google_apis` | System-image package |
| `AVD_NAME` | `cookbook_pixel_api_36` | AVD creation, launch, headless identity check, and deletion |
| `AVD_DEVICE` | `pixel_7` | Hardware profile for AVD creation |

For a custom SDK directory:

```bash
export ANDROID_HOME="/path/to/Android/Sdk"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
make validate
```

Except for `ANDROID_HOME`, the file assigns values unconditionally. Edit the file to change those defaults; exporting a same-named variable before running Make will not override them.

## Optional Build Tools

`ANDROID_BUILD_TOOLS_VERSION="36.0.0"` selects `build-tools;36.0.0` and `$ANDROID_HOME/build-tools/36.0.0`. It is assigned unconditionally; edit `config/android.env` to change it.

`make install-build-tools` uses this setting directly. `config/build-packages.txt` currently records `build-tools;36.0.0` as a reference but is not read by the installer or validator. Keep that reference consistent when changing the version.

An existing directory is sufficient for the installer to skip installation; it does not repair missing binaries. Run `make validate-build-tools` separately. See [Build Tools](./build-tools.md).

## Boot and shutdown settings

| Variable | Default | Desktop workflow | Headless workflow |
| --- | --- | --- | --- |
| `EMULATOR_BOOT_TIMEOUT_SECONDS` | `180` | Boot polling budget | Boot polling budget |
| `EMULATOR_BOOT_POLL_INTERVAL_SECONDS` | `2` | Delay between boot checks | Not used; fixed at 1 second |
| `EMULATOR_NO_GPU_ACCERLATION` | `true` | Adds `-gpu software` for a newly launched emulator | Not used by the headless launcher |
| `EMULATOR_NO_SNAPSHOT_LOAD` | `true` | Adds `-no-snapshot-load` on start | Not used; start always uses `-no-snapshot` |
| `EMULATOR_NO_BOOT_ANIMATION` | `true` | Adds `-no-boot-anim` on start | Not used; flag is always enabled |
| `EMULATOR_PORT` | `5554` | Not used | Not read; launcher hardcodes port 5554 |
| `EMULATOR_SERIAL` | `emulator-5554` | Not used | Library overwrites it with `emulator-5554` |
| `EMULATOR_STOP_TIMEOUT_SECONDS` | `30` | Not used; stop hardcodes 30 seconds | Not used; stop uses a fixed 5-second TERM grace period |
| `EMULATOR_POLL_INTERVAL_SECONDS` | `2` | Not used | Not used |

Desktop reset always adds `-wipe-data -no-snapshot-load -no-boot-anim`. Its wait for the previous emulator to disconnect has no timeout.

Polling budgets count sleep time. They do not bound individual ADB calls or total elapsed time.

## Hosted runner SDK and AVD paths

The hosted workflow resolves the SDK from nonempty `ANDROID_HOME`, falling back to `ANDROID_SDK_ROOT`, then exports both variables to the same directory. Local scripts still use the `ANDROID_HOME` default from `config/android.env`; they do not generally provide that fallback.

The workflow sets `ANDROID_AVD_HOME=$RUNNER_TEMP/android-avd` and creates that directory before AVD creation. This isolates job AVDs from other runner defaults. The workflow-level API value does not override the unconditional assignments in `config/android.env`. See [hosted emulator CI](./hosted-emulator-ci.md).

## Runtime PID files

`HEADLESS_PID_FILE` is an optional environment override shared by headless start and stop. When unset or empty, both use `artifacts/headless-emulator.pid`. A custom path must have an existing, writable parent directory.

The CI wrapper creates a private temporary directory with `mktemp`, using `${TMPDIR:-/tmp}`, then exports `HEADLESS_PID_FILE` for its child scripts. This separates CI ownership from a previous manual session. Successful cleanup removes that directory; failed cleanup retains it and prints the PID path. The emulator log remains at `artifacts/headless-emulator.log` and is overwritten on launch. See [CI and cleanup](./ci-cleanup.md).

## SDK packages

`config/packages.txt` contains:

```text
platform-tools
emulator
platforms;android-36
```

The installer ignores blank lines and comments, then also checks `ANDROID_PLATFORM` and the host-specific system image. It skips installed package IDs rather than updating them. Package revisions are not locked.

The validator checks the four expected IDs: Platform Tools, Emulator, the configured platform, and the system image. It does not validate arbitrary extra entries added to `packages.txt`.

## Keep related settings consistent

If a future change adjusts the API level, update both `ANDROID_API_LEVEL` and the platform entry in `packages.txt`. The default AVD name and system-image path derive from that API level.

AVD creation checks for an existing name; it does not repair an existing AVD after a configuration change. The integration test also hardcodes `cookbook_pixel_api_36`, so changes to the AVD name require a matching test change.

This release retains API 36 and the existing SDK management tools. See [setup](./setup.md) for the target and migration scope.

## ADB connection settings

`adb-connection` and `adb-recover` forward Make's `SERIAL`, which defaults to `emulator-5554`. Supply a nonempty positional serial, or pass `SERIAL=` so the scripts can use the exported `DEVICE_SERIAL`. `adb-connection` auto-selects a unique ready non-emulator device when both inputs are empty. `adb-recover` requires a serial. `adb-recover` reads `ADB_RECOVERY_TIMEOUT` from the environment and defaults to 10 seconds per readiness wait. See [ADB connection and recovery](./adb-connection.md).

`device-select` also defaults to `SERIAL=emulator-5554` in Make. If the positional serial and `DEVICE_SERIAL` are both set, they must match. Use `SERIAL=` to take the environment value. With both inputs empty, selection requires exactly one ready ADB entry. [Multi-device selection](./multi-device.md)

## Physical-device serial selection

`physical-device-check`, `physical-device-facts`, and `fastboot-check` forward Make's `SERIAL` argument to their scripts. A nonempty positional serial takes precedence over the `DEVICE_SERIAL` environment variable. The Makefile defaults `SERIAL` to `emulator-5554`. For automatic selection, pass `SERIAL=` to Make and leave `DEVICE_SERIAL` unset. With neither serial passed to the script, ADB commands require exactly one authorized non-emulator transport; Fastboot lists all visible serials. These scripts do not source `config/android.env`. See [physical devices](./physical-device.md) and [Fastboot](./fastboot.md).

`EMULATOR_NO_GPU_ACCERLATION` uses the spelling currently in source. Edit it in `config/android.env`; its unconditional assignment overwrites an environment value. Desktop reset does not read this toggle.

## Bootloader lifecycle settings

`bootloader-enter`, `bootloader-exit`, and `bootloader-cycle` require a serial and use it in both modes. Make defaults to `SERIAL=emulator-5554`. For a physical device, pass `SERIAL=ABC123` or use `DEVICE_SERIAL=ABC123 make bootloader-cycle SERIAL=` to select it through the environment.

| Environment variable | Default | Waits for |
| --- | --- | --- |
| `FASTBOOT_WAIT_TIMEOUT` | 30 seconds | The serial to appear in `fastboot devices` |
| `ADB_WAIT_TIMEOUT` | 60 seconds | The serial to appear in ADB state `device` |

The scripts read these settings from the environment. See [ADB ↔ Fastboot lifecycle](./adb-fastboot-lifecycle.md) for command examples and polling behavior.

## Device preflight and offline image checks

Pass overrides on the Make command line. These targets do not read `config/android.env`.

| Make variable | Default | Used by |
| --- | --- | --- |
| `SERIAL` | `emulator-5554` | [Provisioning preflight](./provisioning-fundation.md) requires a serial. Use `SERIAL=` to fall back to an exported `DEVICE_SERIAL`. |
| `IMAGE_DIR` | `tests/fixtures/factory_image` | Both [factory image commands](./factory-image.md) read an extracted directory relative to the working directory or an absolute path. |
| `PRODUCT` | `test_device` | Validation compares this string with the value of `require product`. |

The image targets invoke `python` on PATH directly. Activate the project environment first if needed. The Make variable `PYTHON` used by the test targets has no effect on these commands.
