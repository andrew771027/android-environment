# ADB connection state and recovery

Use `make adb-connection` to check the ADB state of a specific serial. If a physical device is missing from ADB, check host USB visibility and make sure USB debugging is enabled. Accept the RSA prompt on the unlocked device when ADB reports `unauthorized`. See [USB diagnostics](./usb-diagnostics.md) and [physical devices](./physical-device.md).

```bash
adb devices
make adb-connection SERIAL=ABC123
```

Replace `ABC123` with the device serial. The Makefile defaults to `emulator-5554`. The scripts use a nonempty positional argument first, then `DEVICE_SERIAL`, so use `make adb-connection SERIAL=` if you set `DEVICE_SERIAL` in the environment. `adb-connection` selects the only ready non-emulator device if both inputs are empty. It fails when there are zero or multiple ready non-emulator entries. `adb-recover` requires a serial. To select from both emulators and physical devices, use the multi-device command. [Multi-device selection](./multi-device.md)

## Connection results

| ADB state | Script exit | Next step |
| --- | --- | --- |
| `device` | 0 | The transport is ready for ADB commands. For emulator boot readiness, use [runtime validation](./validation.md#check-runtime-readiness). |
| `unauthorized` | 2 | Unlock the device and accept its USB debugging RSA prompt. |
| `offline` | 3 | Try recovery for the serial. |
| Serial missing from the list | 4 | Check USB visibility for a wired device, then check the serial again. |
| Unexpected state, missing serial or missing ADB | 1 | Check the script diagnostic and confirm that Platform Tools is on `PATH`. |

The numbers are script exit codes. Make itself reports a failed recipe as exit code 2. If `adb devices` fails during the initial state query, the script propagates the command failure.

## Recover a transport

```bash
make adb-recover SERIAL=ABC123
ADB_RECOVERY_TIMEOUT=5 make adb-recover SERIAL=ABC123
```

- `device` returns success without recovery commands. `unauthorized` returns 2 and asks for on-device approval.
- `offline` first runs `adb -s SERIAL reconnect` and waits for the serial to report `device`. If it is still unavailable, recovery restarts the server and checks again.
- A missing serial in the ADB listing goes straight to a server restart and waits for the serial to appear as `device`.
- Recovery exits 1 if the final readiness check fails or the initial state is unsupported. A server command failure also ends recovery with a nonzero status.

The wait uses `ADB_RECOVERY_TIMEOUT` seconds per attempt, with a default of 10. The script polls the requested serial roughly once per second and checks again after the polling loop. The timeout governs the polling loop and does not limit individual ADB calls.

## Restart the ADB server

```bash
make adb-server-restart
```

This runs `adb kill-server` followed by `adb start-server`. ADB clients using that server can lose their active sessions across devices and emulators. The Make target returns after starting the server and device readiness can be checked with `make adb-connection SERIAL=ABC123`.

## Verification

The 13 fake-ADB unit cases exercise helper functions for state parsing, reconnect, server restart and wait results. See [testing](./testing.md) for recorded results and limits.
