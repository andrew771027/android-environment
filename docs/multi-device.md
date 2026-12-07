# Android Environment v0.5.3 — Multi-Device Environment

## Overview

Android Environment v0.5.3 introduces deterministic device selection for workstations connected to multiple Android execution targets.

Previous versions established:

```text
USB visibility
      |
      v
ADB connection state
```

v0.5.3 answers the next question:

> When multiple Android devices are available, which device should the workload use?

The primary design goal is safety.

Automation must never silently select an arbitrary device when the selection is ambiguous.

---

## Motivation

A development workstation may contain:

```text
Workstation
├── Physical Pixel A
├── Physical Pixel B
├── OnePlus
└── Android Emulator
```

ADB can expose all of these through:

```bash
adb devices
```

Example:

```text
ABC123          device
DEF456          device
emulator-5554   device
```

A test workload must therefore identify its intended target explicitly or apply a deterministic selection policy.

---

## Device Inventory

v0.5.3 introduces a local ADB inventory.

Run:

```bash
make device-inventory
```

Example:

```text
SERIAL                 TYPE         STATE
ABC123                 physical     device
DEF456                 physical     offline
emulator-5554          emulator     device
```

Each target contains three basic attributes:

```text
serial
type
state
```

The type is classified as:

```text
emulator-*   → emulator
other serial → physical
```

The state comes from ADB.

Examples include:

```text
device
offline
unauthorized
```

---

## READY Device

For v0.5.3, a device is considered READY for selection only when:

```text
ADB state == device
```

Therefore:

```text
offline
unauthorized
```

remain visible in inventory but are not selectable as READY targets.

This separates:

```text
known device
```

from:

```text
usable device
```

---

## Deterministic Selection

The selection policy is:

```text
Explicit serial provided?
        |
        +-- yes
        |     |
        |     v
        | validate serial exists
        |     |
        | validate state == device
        |     |
        | select exact target
        |
        +-- no
              |
              v
       count READY devices
              |
       +------+------+
       |             |
       0             1
       |             |
      FAIL         select
       |
       +---- 2+ → FAIL ambiguity
```

The selector never chooses the first device from an arbitrary list.

---

## Explicit Serial

Use:

```bash
make device-select SERIAL=ABC123
```

This expresses a strict expectation:

> Use ABC123 and no other device.

If ABC123 is absent, selection fails.

If ABC123 is offline, selection fails.

The selector does not fall back to another connected device.

---

## Expected Serial

An expected serial acts as an identity assertion.

For example:

```text
Expected:
ABC123

Inventory:
ABC123 device
DEF456 device
```

Result:

```text
ABC123
```

But:

```text
Expected:
ABC123

Inventory:
DEF456 device
```

must fail.

The presence of another healthy device does not satisfy the requirement.

---

## Zero Devices

If no READY device exists:

```text
Inventory:
<none>
```

or:

```text
ABC123 offline
```

automatic selection fails.

This prevents a workload from starting without a valid execution target.

---

## Multiple Devices

If multiple READY targets exist:

```text
ABC123 device
DEF456 device
```

and no serial is specified, selection fails.

Example:

```text
Multiple READY Android devices found.

Specify one explicitly:

make device-select SERIAL=<serial>
```

This is intentional collision protection.

---

## Emulator and Physical Device

Physical and virtual Android targets can coexist.

Example:

```text
ABC123          physical    device
emulator-5554   emulator    device
```

Both are valid Android execution targets.

v0.5.3 does not automatically prefer the physical device or the emulator.

Without an explicit serial, this inventory is ambiguous and selection fails.

The caller must specify the intended target.

---

## Configuration Collision

Android Environment can receive a target serial from different configuration sources.

For example:

```text
CLI:
SERIAL=ABC123
```

and:

```text
Environment:
DEVICE_SERIAL=DEF456
```

These values express conflicting intent.

v0.5.3 treats this as a configuration collision and fails.

It does not silently decide that one source has higher priority.

If both sources specify the same serial, selection is valid.

---

## Why Fail Instead of Guess?

Consider:

```text
Expected:
Pixel A

Actually selected:
Pixel B
```

The test may still run successfully.

This creates a dangerous result:

```text
green test
wrong device
```

A visible failure is safer than a successful execution against the wrong target.

Therefore the design principle is:

> Ambiguity is an error.

---

## Local Inventory

The v0.5.3 inventory is intentionally lightweight.

It is derived directly from:

```bash
adb devices
```

and exists only for the current workstation.

It is not yet:

```text
persistent inventory
central database
reservation system
device farm inventory
```

Those capabilities belong to later infrastructure layers.

---

## Responsibility Boundary

Android Environment is responsible for:

```text
What Android targets exist?

Which are usable?

Which target is expected?

Can selection be made deterministically?
```

The workload is responsible for:

```text
What test should run on the selected target?
```

Conceptually:

```text
Android Environment
        |
        v
Inventory
        |
        v
Selection
        |
        v
Selected serial
        |
        v
Android Cookbook / Device Test Runner
```

---

## Integration with ADB Connection State

v0.5.2 established:

```text
unauthorized
offline
device
```

v0.5.3 consumes that state.

For example:

```text
ABC123 unauthorized
DEF456 device
```

If the caller expects:

```text
ABC123
```

selection fails.

It does not choose DEF456 simply because DEF456 is healthy.

Identity and availability are separate requirements.

---

## Collision Protection

v0.5.3 protects against several classes of collision.

### Multiple READY devices

```text
ABC123 device
DEF456 device
```

without explicit selection.

Result:

```text
FAIL
```

### Expected serial missing

```text
Expected ABC123

Inventory:
DEF456 device
```

Result:

```text
FAIL
```

### Expected serial unavailable

```text
Expected ABC123

Inventory:
ABC123 offline
```

Result:

```text
FAIL
```

### Conflicting configuration

```text
CLI:
ABC123

Environment:
DEF456
```

Result:

```text
FAIL
```

---

## Testing Strategy

Unit tests use a fake `adb` executable injected through `PATH`.

This allows deterministic simulation of:

```text
zero devices
single device
multiple devices
offline device
unauthorized device
emulator
physical device
```

without requiring real hardware.

The tests primarily verify selection policy rather than ADB itself.

---

## Acceptance Matrix

| Inventory | Expected | Result |
|---|---|---|
| none | none | fail |
| ABC/device | none | ABC |
| ABC/offline | none | fail |
| ABC/unauthorized | none | fail |
| ABC + DEF/device | none | fail |
| ABC + DEF/device | ABC | ABC |
| DEF/device | ABC | fail |
| ABC/offline | ABC | fail |
| ABC + emulator/device | none | fail |
| ABC + emulator/device | emulator serial | emulator |

The selector should behave deterministically for every row.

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
```

---

## Future Extensions

Potential later capabilities include:

```text
device reservation
exclusive ownership
worker assignment
lock files
USB topology
hub / port mapping
persistent inventory
device health
central controller
```

These are intentionally outside v0.5.3.

v0.5.3 only establishes deterministic local selection.

---

## Key Learning

The central lesson of v0.5.3 is:

> Device availability is not enough; device identity matters.

A reliable automation system must know:

```text
what devices exist
        |
which devices are healthy
        |
which device is expected
        |
whether selection is ambiguous
```

Only then should a workload begin.

This moves Android Environment from device discovery toward device resource management.