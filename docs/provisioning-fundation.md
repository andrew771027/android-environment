# Android Environment v0.6.0 — Provisioning Foundation

## Check the device mode

Run the [preflight script](../scripts/provisioning_check.sh) from the repository root with both `adb` and `fastboot` on PATH.

```bash
make provisioning-check
make provisioning-check SERIAL=ABC123
DEVICE_SERIAL=ABC123 make provisioning-check SERIAL=
```

The first command checks `emulator-5554`. Replace ABC123 with your serial. A nonempty positional serial takes precedence over `DEVICE_SERIAL`. If both are empty the script fails.

The [mode helper](../scripts/lib/provisioning.sh) checks the exact serial in this order.

| Observation | Mode | Result |
| --- | --- | --- |
| `adb devices` reports state `device` | `android` | Reports transport readiness. Boot completion is a separate check. |
| Otherwise the serial appears in `fastboot devices` | `fastboot` | Queries `product`, `current-slot` and `unlocked` using `fastboot -s SERIAL getvar`. |
| Neither check matches | `unknown` | Exits with an error. Check the serial, transport and ADB authorization. |

Empty Fastboot values display as `unknown`. A failed query can stop the script under `pipefail`. A locked device can pass preflight. The helper does not distinguish bootloader Fastboot from fastbootd.

Preflight never switches modes, unlocks or flashes the device. See [ADB and Fastboot lifecycle](./adb-fastboot-lifecycle.md) for explicit transitions. The [offline image checks](./factory-image.md) added in v0.6.1 run independently.

The following sections describe the broader design. Recovery detection, compatibility checks, plan generation and flashing remain outside the implemented preflight.

## Safety Model

Device provisioning can modify persistent firmware and partitions.

Incorrect provisioning may cause:

```text
data loss
boot failure
AVB verification failure
partition incompatibility
rollback rejection
unbootable devices
```

Therefore Android Environment uses a validation-first architecture.

The preferred model is:

```text
Inspect
   |
   v
Validate
   |
   v
Plan
   |
   v
Review
   |
   v
Apply
   |
   v
Verify
```

Mutation should not be the first operation.

---

## Provisioning States

A physical Android device can expose several relevant control environments.

```text
Android OS
    |
    | ADB
    |
    +------------------+
    |                  |
    v                  v
Bootloader          Recovery
Fastboot              |
    |                  |
    |                  v
    |               fastbootd
    |
    +------------------+
```

These environments serve different purposes and should not be treated as equivalent.

---

## Android OS

Normal Android runtime provides the ADB interface.

Typical operations include:

```text
device inspection
system properties
package management
log collection
runtime validation
```

Provisioning workflows normally leave Android before modifying firmware.

---

## Bootloader / Fastboot

Bootloader Fastboot provides a lower-level interface to device firmware and partitions.

v0.6 initially uses Fastboot for:

```text
device identity
bootloader metadata
slot information
provisioning preflight
```

rather than immediately performing partition writes.

---

## Recovery

Recovery is a separate boot environment used for maintenance and update operations.

It may expose ADB and can participate in OTA and recovery workflows.

Recovery should be treated as a distinct state from normal Android runtime.

---

## Fastbootd

Modern Android devices may provide userspace Fastboot through fastbootd.

Fastbootd runs in an Android userspace/recovery environment and supports operations required by modern partition architectures such as dynamic partitions.

Bootloader Fastboot and fastbootd should therefore be represented as separate provisioning states even though both use the Fastboot protocol.

---

## Factory Image

A Factory Image is a package containing firmware and Android partition images required to restore or provision a device.

A typical extracted package may include images such as:

```text
boot.img
vendor_boot.img
dtbo.img
vbmeta.img
system.img
vendor.img
product.img
```

The exact image set varies by device and Android build.

A Factory Image should be inspected before any flashing operation.

---

## Partition Image

A partition image represents the contents intended for a specific Android partition.

Examples include:

```text
boot
vendor_boot
system
vendor
product
vbmeta
```

A partition image should never be selected for flashing purely because its filename exists.

The provisioning system should validate:

```text
target device
expected product
image package
partition name
build compatibility
security requirements
```

before constructing a provisioning plan.

---

## Factory Image Inspection

The v0.6.1 inspector reads an already extracted directory and can print a JSON manifest.

Example:

```text
Factory Image

Product:
  example_device

Partitions:
  boot
  vendor_boot
  dtbo
  vbmeta
  system
  vendor
  product
```

Each partition image should also record:

```text
filename
file size
SHA-256
```

The manifest describes the files at inspection time.

---

## Build Validation (design goals)

Provisioning should validate several layers before mutation.

### File Validation

```text
archive exists
archive readable
images non-empty
hashes available
```

### Package Validation

```text
android-info.txt present
required images present
vbmeta present
```

### Device Compatibility

```text
expected device product
actual device product
slot layout
bootloader requirements
```

### Security Compatibility

Potential checks include:

```text
AVB metadata
signature verification
security patch level
rollback constraints
```

### Post-Provision Validation

After provisioning:

```text
ADB returns
expected product
expected build fingerprint
expected SDK
expected security patch level
```

should be verified.

---

## Provisioning Plan

Provisioning should be represented as data before it becomes commands.

Conceptually:

```text
Factory Image
      |
      v
Image Manifest
      |
      v
Compatibility Validation
      |
      v
Provisioning Plan
```

A plan might describe:

```text
Device:
  ABC123

Product:
  example

Steps:
  boot
  vendor_boot
  system
  vendor
```

A dry-run should display this plan without changing the physical device.

---

## Dry Run First

The default provisioning mode should be:

```text
DRY RUN
```

This means:

```text
validate device
validate image
construct plan
print plan
```

but not:

```text
write partition
erase partition
unlock bootloader
```

Actual mutation should require a separate explicit action.

---

## Factory Image vs Full OTA

Factory Images can restore device firmware but commonly require an unlocked bootloader and may erase user data.

Full OTA packages can often restore or update a Pixel without unlocking the bootloader or wiping the device.

The provisioning system should therefore distinguish:

```text
Factory Image Provisioning
```

from:

```text
OTA Provisioning
```

rather than assuming Factory Image flashing is always the preferred recovery method.

---

## Verified Boot

Android Verified Boot protects the integrity of bootable Android software.

Factory Image validation may use `vbmeta.img` and Android Verified Boot tooling rather than implementing verification internally.

Potential future checks include:

```text
vbmeta digest
AVB chain verification
partition signature verification
```

These should remain separate from basic file hashing.

---

## Anti-Rollback

Modern Android devices can enforce rollback protection.

A build that is older than the currently permitted bootloader or security rollback level may be rejected or may produce unsafe device states.

Provisioning validation must therefore treat:

```text
newer build
```

and:

```text
compatible build
```

as separate concepts.

---

## Version Roadmap (planned after v0.6.1)

```text
v0.6.0
Provisioning Foundation
    |
    v
v0.6.1
Factory Image Inspection & Validation
    |
    v
v0.6.2
Build Compatibility Validation
    |
    v
v0.6.3
Bootloader / Recovery / Fastbootd Lifecycle
    |
    v
v0.6.4
Provisioning Plan / Dry Run
    |
    v
v0.6.5
Controlled Provisioning
```

---

## Responsibility Boundary

Android Environment is responsible for:

```text
device state
device identity
build compatibility
image validation
provisioning lifecycle
post-provision validation
```

It should not silently make destructive policy decisions.

Examples requiring explicit policy include:

```text
unlock bootloader
wipe user data
downgrade firmware
erase partitions
disable verification
```

---

## Key Learning

Device Provisioning is not simply:

```text
fastboot flash
```

A reliable provisioning system is:

```text
Device
   +
Build
   +
Compatibility
   +
Security Policy
   +
Execution Plan
   +
Verification
```

The main engineering problem is not issuing the flashing command.

It is ensuring that the command is correct for the specific device, build, state, and security constraints before mutation begins.
