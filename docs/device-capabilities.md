# Android Environment v0.5.5 — Device Capability Detection

## Overview

Android Environment v0.5.5 introduces device capability detection.

Previous versions established:

```text
USB visibility
      |
      v
ADB connection state
      |
      v
Device identity and selection
      |
      v
ADB / Fastboot lifecycle
```

v0.5.5 adds another question:

> What workloads can this Android device support?

A device being connected and healthy does not mean that it is suitable for every test.

---

## Identity, State, and Capability

These concepts should remain separate.

### Identity

Answers:

> Which device is this?

Examples:

```text
serial
manufacturer
model
product
```

### State

Answers:

> Is the device usable right now?

Examples:

```text
device
offline
unauthorized
fastboot
```

### Capability

Answers:

> What can this device support?

Examples:

```text
Android SDK level
CPU ABI
camera
GPS
Bluetooth LE
NFC
display configuration
```

The complete model therefore becomes:

```text
Identity
   +
State
   +
Capabilities
```

---

## Capability Sources

v0.5.5 obtains information from three Android interfaces.

### System Properties

Examples:

```bash
adb shell getprop ro.product.manufacturer
adb shell getprop ro.product.model
adb shell getprop ro.build.version.sdk
adb shell getprop ro.product.cpu.abilist
```

System properties provide platform and device information.

---

## Package Manager Features

Android exposes device features through Package Manager.

Run:

```bash
adb shell pm list features
```

Example:

```text
feature:android.hardware.camera
feature:android.hardware.location.gps
feature:android.hardware.bluetooth_le
feature:android.hardware.nfc
```

The capability detector uses this information instead of maintaining a hard-coded device-model database.

---

## Display Configuration

Run:

```bash
adb shell wm size
```

and:

```bash
adb shell wm density
```

Example:

```text
Physical size: 1080x2424
Physical density: 420
```

These values describe the Android runtime display configuration.

They should not be treated as a complete physical display specification because Android can apply display overrides.

---

## Capability Profile

Run:

```bash
make device-capabilities SERIAL=ABC123
```

Example:

```text
==========================================
 Android Device Capability Profile
==========================================

Identity:
  Serial:        ABC123
  Type:          physical
  Manufacturer:  Google
  Model:         Pixel
  Product:       example
  Device:        example

Platform:
  Android:       16
  SDK:           36
  ABI List:      arm64-v8a,armeabi-v7a

Display:
  Size:          1080x2424
  Density:       420

Selected Features:
  Camera             yes
  Camera Flash       yes
  GPS                yes
  Bluetooth LE       yes
  NFC                yes
  Touchscreen        yes
  Accelerometer      yes
```

---

## Physical vs Emulator

Both physical and virtual Android targets expose capabilities.

Example:

```text
Physical Device
---------------
type = physical
ABI = arm64-v8a
NFC = yes


Emulator
--------
type = emulator
ABI = x86_64
NFC = no
```

The exact results depend on the actual device or system image.

Android Environment should query capabilities instead of assuming them from the target type.

---

## CPU ABI

CPU ABI is an important workload compatibility property.

Example:

```text
Physical Pixel
    |
    v
arm64-v8a
```

while an Intel-hosted Android Emulator may use:

```text
x86_64
```

An application containing only native ARM libraries may therefore not be suitable for every Emulator configuration.

Capability detection exposes this difference before a workload begins.

---

## SDK Level

Android SDK level can also act as a workload requirement.

For example:

```text
Test requirement:
SDK >= 36
```

A connected device running SDK 35 is healthy but incompatible with that requirement.

Therefore:

```text
Healthy
```

does not imply:

```text
Compatible
```

---

## Feature Detection

The helper:

```text
capability_has_feature
```

checks whether Package Manager reports a given feature.

Example:

```text
android.hardware.camera
```

or:

```text
android.hardware.nfc
```

This creates a reusable primitive for workload compatibility.

---

## Capability Requirement

Run:

```bash
make device-require \
    SERIAL=ABC123 \
    FEATURE=android.hardware.nfc
```

If supported:

```text
[ OK ] Required capability is available
```

If missing:

```text
[ERROR]
Required capability is not available:
android.hardware.nfc
```

The command does not attempt to enable or emulate the missing capability.

It simply rejects the incompatible target.

---

## Precondition

Capability collection requires:

```text
ADB state == device
```

An offline or unauthorized target should not produce a successful capability profile.

The lifecycle is:

```text
select device
      |
      v
validate ADB state
      |
      v
collect capabilities
```

---

## Capability vs Health

Capability describes what a device can support.

Examples:

```text
camera available
NFC available
arm64 ABI
SDK 36
```

Health describes whether the resource is currently operating correctly.

Examples:

```text
battery low
device overheating
USB unstable
camera service crashed
```

v0.5.5 focuses on capability, not device health.

---

## Capability vs Inventory

Inventory answers:

```text
What devices exist?
```

Capability detection answers:

```text
What can each device support?
```

Conceptually:

```text
Device Inventory
      |
      v
ABC123
      |
      v
Capability Detection
      |
      +-- SDK 36
      +-- arm64-v8a
      +-- Camera
      +-- GPS
      +-- NFC
```

---

## Future Workload Matching

A later system may define requirements such as:

```yaml
device_requirements:
  min_sdk: 36

  abi:
    - arm64-v8a

  features:
    - android.hardware.camera
    - android.hardware.nfc
```

A scheduler could compare these requirements with device capability profiles.

This matching and scheduling logic is intentionally outside v0.5.5.

---

## Testing Strategy

Unit tests use a fake `adb` executable.

The fake implementation provides controlled responses for:

```text
getprop
pm list features
wm size
wm density
```

This allows capability parsing and matching primitives to be tested without physical hardware.

Manual validation should additionally compare a physical Android device with an Android Emulator.

---

## Suggested Manual Experiment

Connect:

```text
Physical Android Device
+
Android Emulator
```

Run:

```bash
make device-capabilities SERIAL=<physical>
```

and:

```bash
make device-capabilities SERIAL=emulator-5554
```

Compare:

```text
target type
SDK
ABI
features
display
```

This demonstrates why connection state alone is insufficient for workload selection.

---

## Version Progression

```text
v0.5
Physical Device Foundation
    |
    v
v0.5.1
USB Diagnostics
    |
    v
v0.5.2
ADB Connection State
    |
    v
v0.5.3
Multi-Device Environment
    |
    v
v0.5.4
ADB ↔ Fastboot Lifecycle
    |
    v
v0.5.5
Device Capability Detection
```

---

## Key Learning

v0.5.5 introduces the distinction between:

```text
Available
```

and:

```text
Compatible
```

A device may be:

```text
connected
authorized
ADB READY
```

but still not satisfy a workload's requirements.

Reliable test infrastructure therefore needs to understand:

```text
Identity
    |
State
    |
Capabilities
    |
Requirements
    |
Workload compatibility
```

Device capability detection is the bridge between device management and future workload scheduling.