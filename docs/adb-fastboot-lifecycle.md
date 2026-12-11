# Android Environment v0.5.4 — ADB ↔ Fastboot Lifecycle

## Overview

Android Environment v0.5.4 introduces controlled state transitions between Android ADB mode and Bootloader/Fastboot mode.

Previous versions established:

```text
USB visibility
      |
      v
ADB connection state
      |
      v
Multi-device selection
```

v0.5.4 adds:

```text
Android
   |
   v
Bootloader
   |
   v
Android
```

The goal is lifecycle management, not device flashing.

---

## State Model

A physical Android device exposes different control interfaces during its boot lifecycle.

```text
Android Running
      |
      | ADB
      |
      v
adb reboot bootloader
      |
      v
Transition
      |
      v
Bootloader
      |
      | Fastboot
      |
      v
fastboot reboot
      |
      v
Android Boot
      |
      v
ADB
```

ADB and Fastboot should therefore be treated as different device states.

---

## Android / ADB Mode

When Android is running:

```bash
adb devices
```

may show:

```text
ABC123    device
```

This represents the normal Android runtime state.

---

## Entering Bootloader Mode

Use:

```bash
adb -s ABC123 reboot bootloader
```

The device leaves Android and enters the Bootloader/Fastboot environment.

During the transition there may be a period where neither:

```bash
adb devices
```

nor:

```bash
fastboot devices
```

reports the device.

This is expected during reboot.

---

## Fastboot Mode

After the transition:

```bash
fastboot devices
```

should report the expected serial.

Example:

```text
ABC123    fastboot
```

Android Environment waits for this condition rather than assuming that the reboot completes immediately.

---

## Returning to Android

Use:

```bash
fastboot -s ABC123 reboot
```

The device leaves Fastboot and boots Android normally.

The environment then waits until:

```bash
adb devices
```

reports:

```text
ABC123    device
```

again.

---

## Waiting for State

State transitions are asynchronous.

Therefore this is unsafe:

```text
adb reboot bootloader

immediately run fastboot operation
```

The correct model is:

```text
request transition
       |
       v
poll expected state
       |
       v
timeout if state never appears
```

Android Environment provides:

```text
wait_for_fastboot
wait_for_adb
```

for this purpose.

---

## Timeouts

Waiting must always be finite.

Example:

```text
ADB -> Fastboot

timeout:
30 seconds
```

and:

```text
Fastboot -> Android / ADB

timeout:
60 seconds
```

Android boot normally requires more initialization than entering the Bootloader.

Timeout values should remain configurable.

---

## Expected Serial

All lifecycle operations use an explicit serial.

Example:

```bash
make bootloader-enter SERIAL=ABC123
```

The serial is preserved across the expected lifecycle:

```text
ABC123 / ADB
      |
      v
ABC123 / Fastboot
      |
      v
ABC123 / ADB
```

The environment does not select another device if the expected serial disappears.

---

## Enter Bootloader

Run:

```bash
make bootloader-enter SERIAL=ABC123
```

Expected flow:

```text
validate ADB state
       |
       v
adb reboot bootloader
       |
       v
wait_for_fastboot
       |
       v
Fastboot READY
```

---

## Return to Android

Run:

```bash
make bootloader-exit SERIAL=ABC123
```

Expected flow:

```text
validate Fastboot state
       |
       v
fastboot reboot
       |
       v
wait_for_adb
       |
       v
ADB READY
```

---

## Full Lifecycle

Run:

```bash
make bootloader-cycle SERIAL=ABC123
```

This validates:

```text
ADB READY
   |
   v
Bootloader transition
   |
   v
Fastboot READY
   |
   v
Android transition
   |
   v
ADB READY
```

No flashing or partition modification occurs.

---

## ADB Ready vs Android Fully Booted

`adb state == device` means the ADB transport is available.

It does not necessarily mean that every Android framework service has finished booting.

A higher-level workload may additionally check:

```bash
adb -s ABC123 shell getprop sys.boot_completed
```

and expect:

```text
1
```

v0.5.4 primarily focuses on transport lifecycle.

---

## Fastboot vs fastbootd

Android supports both Bootloader Fastboot and userspace Fastboot (`fastbootd`).

v0.5.4 focuses only on the normal Bootloader lifecycle:

```text
ADB
 ↕
Bootloader Fastboot
```

It does not use:

```bash
adb reboot fastboot
```

which can enter userspace fastbootd on supported devices.

Fastbootd and dynamic partition management are outside this version's scope.

---

## Safety Boundary

v0.5.4 permits only lifecycle-oriented commands:

```text
adb reboot bootloader
fastboot devices
fastboot reboot
```

It intentionally does not automate:

```text
fastboot flashing unlock
fastboot flash
fastboot erase
fastboot format
```

The purpose is state management, not device provisioning or modification.

---

## Testing Strategy

Unit and integration tests use fake `adb` and `fastboot` executables.

A temporary state file represents the device state.

Example:

```text
device-state = adb
```

When fake ADB receives:

```text
reboot bootloader
```

the state changes to:

```text
device-state = fastboot
```

When fake Fastboot receives:

```text
reboot
```

the state changes back to:

```text
device-state = adb
```

This allows tests to validate real lifecycle semantics without requiring physical hardware.

---

## State Transition Test

The most important integration test validates:

```text
ADB
 |
 v
reboot bootloader
 |
 v
Fastboot
 |
 v
reboot
 |
 v
ADB
```

This is more valuable than testing individual commands independently because the feature itself is a state transition.

---

## Manual Validation

Real validation requires a physical Android device.

Recommended sequence:

```bash
make device-inventory
```

then:

```bash
make bootloader-enter SERIAL=ABC123
```

verify:

```bash
fastboot devices
```

then:

```bash
make bootloader-exit SERIAL=ABC123
```

verify:

```bash
adb devices
```

The same expected serial should return.

---

## Responsibility Boundary

Android Environment manages:

```text
device identity
device mode
state transition
readiness
timeout
```

It does not decide what destructive Bootloader operations should be executed.

Higher-level provisioning workflows, if introduced later, should consume this lifecycle capability separately.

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

## Key Learning

v0.5.4 introduces a fundamental infrastructure concept:

> A device is not simply online or offline. It moves through operational states.

The lifecycle becomes:

```text
ADB_READY
    |
    v
TRANSITIONING
    |
    v
FASTBOOT_READY
    |
    v
TRANSITIONING
    |
    v
ADB_READY
```

Reliable automation requests a transition, waits for the expected state, validates the same identity, and fails on timeout.

This is device lifecycle orchestration rather than simple command execution.