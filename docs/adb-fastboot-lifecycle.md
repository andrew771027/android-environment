# ADB ↔ Fastboot lifecycle

Use SDK Platform Tools with both `adb` and `fastboot` on `PATH`. For a supported physical device, enable USB debugging, accept the RSA prompt, and use `make device-inventory` to find its ADB serial before rebooting. The device must report the same serial in both modes.

## Commands

| Command | Starting condition | Success condition |
| --- | --- | --- |
| `make bootloader-enter SERIAL=ABC123` | `adb devices` reports `ABC123` in state `device` | After `adb -s ABC123 reboot bootloader`, `fastboot devices` lists `ABC123` |
| `make bootloader-exit SERIAL=ABC123` | `fastboot devices` lists `ABC123` | After `fastboot -s ABC123 reboot`, `adb devices` reports `ABC123` in state `device` |
| `make bootloader-cycle SERIAL=ABC123` | `adb devices` reports `ABC123` in state `device` | Enter and exit both succeed for the same serial |

Set `SERIAL` explicitly for physical hardware because Make defaults it to `emulator-5554`. The scripts take the first nonempty positional serial, then fall back to `DEVICE_SERIAL`. Use `DEVICE_SERIAL=ABC123 make bootloader-cycle SERIAL=` to pass the environment value through. An empty serial after fallback fails. The scripts use the resolved serial throughout the operation and perform no automatic device selection.

## Waits and failure handling

| Environment variable | Default | Used by |
| --- | --- | --- |
| `FASTBOOT_WAIT_TIMEOUT` | 30 seconds | `bootloader-enter` and the enter phase of `bootloader-cycle` |
| `ADB_WAIT_TIMEOUT` | 60 seconds | `bootloader-exit` and the exit phase of `bootloader-cycle` |

For example, `FASTBOOT_WAIT_TIMEOUT=45 ADB_WAIT_TIMEOUT=90 make bootloader-cycle SERIAL=ABC123` changes both waits. Use whole seconds. The helpers check immediately, sleep one second between checks, and check again at the end of the wait. Time spent in each listing command is additional. An individual listing or reboot command has no separate timeout.

Missing tools or serial, a failed source-mode check, a failed reboot command, or a readiness timeout causes the script to fail. The cycle stops at the first failed phase. If a reboot was already requested, check the current mode with `adb devices` and `fastboot devices` before choosing the next command. If the device exposes a different serial in the destination mode, the wait for the original serial expires.

The Fastboot check matches the first field of `fastboot devices`. It verifies serial visibility only, so the listing alone cannot distinguish bootloader Fastboot from userspace Fastboot (`fastbootd`). The enter command requests bootloader mode. The lifecycle scripts issue mode-change and reboot commands only.

ADB readiness means the transport reports `device`. For workloads that need Android to finish booting, also check that `adb -s ABC123 shell getprop sys.boot_completed` returns `1`.

## Manual verification

Run the phases separately on a supported physical device to observe both modes.

```bash
make device-inventory
make bootloader-enter SERIAL=ABC123
make fastboot-check SERIAL=ABC123
make bootloader-exit SERIAL=ABC123
adb devices
```

Replace `ABC123` with the device serial. The last command should show that serial in state `device`. Use [Fastboot visibility](./fastboot.md) for standalone checks and [ADB connection and recovery](./adb-connection.md) for Android-mode diagnostics.

The 11 bootloader unit cases use fake `adb` and `fastboot` executables with a shared state file. They cover readiness, successful waits and timeouts, the two reboot commands, and a full round trip through the helpers and cycle script. Hardware verification remains pending. See [testing](./testing.md) for results and coverage limits.
