# ADB device inventory and selection

Use the inventory to review the devices visible to the local ADB server. Use a ready serial from the inventory with the command you plan to run.

```bash
make device-inventory
adb -s ABC123 shell
```

Replace `ABC123` with a serial from the inventory. To check a selection, run `make device-select SERIAL=ABC123`. On success it prints the serial, type, and state.

## Read the inventory

`make device-inventory` shows `SERIAL`, `TYPE`, and `STATE` from `adb devices`, followed by the total number of entries. A serial starting with `emulator-` is labeled `emulator`. All other serials are labeled `physical`, including devices connected over the network.

Selection treats ADB state `device` as ready. For an emulator, check Android boot completion separately. For `unauthorized` or `offline`, follow the ADB connection guide. [Runtime readiness](./validation.md#check-runtime-readiness) · [ADB connection and recovery](./adb-connection.md)

## Choose a target

| Command | Requested serial |
| --- | --- |
| `make device-select` | `emulator-5554`, the Makefile default |
| `make device-select SERIAL=ABC123` | `ABC123` |
| `DEVICE_SERIAL=ABC123 make device-select SERIAL=` | `ABC123`, from the environment |
| `env -u DEVICE_SERIAL make device-select SERIAL=` | Automatic selection |

When the positional serial and `DEVICE_SERIAL` are both nonempty, they must match. To use an explicit serial with a conflicting value already exported, unset `DEVICE_SERIAL` for that command. An explicit serial must exist and have state `device`.

Automatic selection succeeds when exactly one entry has state `device`. Emulators and physical devices are equally eligible. With multiple ready entries, the command prints the inventory to standard error and asks for an explicit serial.

| Selection result | Script exit |
| --- | --- |
| Ready target selected | 0 |
| ADB missing, conflicting serials, explicit serial missing or unready, or no ready target | 1 |
| Multiple ready targets during automatic selection | 6 |
| Inventory type lookup interrupted by SIGPIPE | 141 |

These are script exit codes. Make reports a failed recipe with exit code 2. Both scripts require `adb` on `PATH`. A failed `adb devices` query can appear as an empty inventory or a missing target. Run `adb devices` directly to diagnose the query.

With multiple entries, a successful match can still exit 141 if the type lookup stops reading before later inventory rows are written. If this happens, find the intended entry with `make device-inventory`, confirm its state with `make adb-connection SERIAL=ABC123`, and pass its serial directly to `adb -s ABC123`.

Selection reads the inventory more than once. If a device disconnects or changes state, refresh the inventory and retry. See the recorded fake-ADB coverage and limits. [Testing](./testing.md)

### Acceptance matrix

`Expected` is the requested serial. `none` in that column means automatic selection. In the inventory column, `none` means no entries, and `/device` applies to both entries in a pair.

| Inventory             | Expected        | Result   |
| --------------------- | --------------- | -------- |
| none                  | none            | fail     |
| ABC/device            | none            | ABC      |
| ABC/offline           | none            | fail     |
| ABC/unauthorized      | none            | fail     |
| ABC + DEF/device      | none            | fail     |
| ABC + DEF/device      | ABC             | ABC      |
| DEF/device            | ABC             | fail     |
| ABC/offline           | ABC             | fail     |
| ABC + emulator/device | none            | fail     |
| ABC + emulator/device | emulator serial | emulator |
