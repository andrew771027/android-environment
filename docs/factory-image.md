# Android Environment v0.6.1 — Factory Image Inspection and Validation

## Overview

Android Environment v0.6.1 introduces Factory Image inspection and validation.

v0.6.0 focuses on the physical device:

```text
device mode
Fastboot metadata
provisioning preflight
```

v0.6.1 focuses on the provisioning input:

```text
Factory Image
partition images
metadata
hashes
```

The version remains read-only.

No partition is flashed.

---

## Goal

Before a Factory Image can become a provisioning input, Android Environment should answer:

```text
Does the package exist?
Does it contain metadata?
What partition images exist?
Are the images non-empty?
What are their hashes?
Does the package target the expected product?
```

The basic workflow is:

```text
Factory Image
      |
      v
Inspect
      |
      v
Manifest
      |
      v
Validate
      |
      v
Approved Provisioning Input
```

Approval does not yet mean the image is flashed.

---

## Factory Image Fixture

Tests use:

```text
tests/fixtures/factory_image/
├── android-info.txt
├── boot.img
├── vendor_boot.img
└── vbmeta.img
```

The `.img` files are intentionally tiny fake files.

They are not valid Android partition images.

They exist only to test:

```text
file discovery
partition naming
file size
SHA-256
validation policy
```

---

## Android Info

The teaching fixture contains:

```text
require product=test_device
build-id=TEST.2026.001
security-patch=2026-12-05
```

`android-info.txt` acts as package metadata.

v0.6.1 treats its contents as validation input rather than executable instructions.

---

## Inspection

Run:

```bash
make factory-image-inspect \
  IMAGE_DIR=tests/fixtures/factory_image
```

The inspector reports:

```text
metadata
partition names
partition filenames
file sizes
SHA-256
```

Example:

```text
Partition Images:

boot
vendor_boot
vbmeta
```

---

## SHA-256

Every discovered partition image receives a SHA-256 digest.

Conceptually:

```text
boot.img
   |
   v
SHA-256
   |
   v
immutable content identifier
```

This helps distinguish:

```text
same filename
```

from:

```text
same content
```

A filename alone is not sufficient provenance.

---

## Validation

Run:

```bash
make factory-image-validate \
  IMAGE_DIR=tests/fixtures/factory_image \
  PRODUCT=test_device
```

Validation checks:

```text
android-info.txt exists
partition images exist
required images exist
images are non-empty
expected product matches
```

---

## Expected Product

The expected product is provided by the caller.

Example:

```text
Expected:
test_device

Factory Image:
test_device
```

Result:

```text
PASS
```

But:

```text
Expected:
other_device

Factory Image:
test_device
```

must fail.

The validator never silently accepts an image for another product.

---

## Required Partitions

v0.6.1 uses a small teaching requirement:

```text
boot
vbmeta
```

The actual required image set can differ between devices and builds.

Therefore this version does not attempt to define a universal Android partition list.

Its purpose is to establish the validation mechanism.

---

## Inspection vs Validation

Inspection answers:

> What exists?

Validation answers:

> Is what exists acceptable?

These are intentionally separate.

```text
Factory Image
      |
      v
Inspection
      |
      v
Facts
      |
      v
Validation
      |
      v
Policy Result
```

This separation becomes important as provisioning rules grow.

---

## Partition Inventory

A Factory Image should not be treated as one monolithic Android binary.

It may contain multiple partition images such as:

```text
boot
vendor_boot
dtbo
vbmeta
system
vendor
product
```

The exact set varies by target device and Android build.

The inspector therefore discovers images rather than hard-coding every possible partition.

---

## Validation Failure Examples

### Missing Metadata

```text
android-info.txt missing
```

Result:

```text
FAIL
```

### No Partition Images

```text
android-info.txt
```

but no:

```text
*.img
```

Result:

```text
FAIL
```

### Product Mismatch

```text
expected:
device_a

image:
device_b
```

Result:

```text
FAIL
```

### Missing Required Partition

Requirement:

```text
boot
vbmeta
```

Image contains:

```text
boot
```

Result:

```text
FAIL
```

### Empty Image

```text
boot.img
size = 0
```

Result:

```text
FAIL
```

---

## Testing Strategy

Tests use a deterministic local Factory Image fixture.

No real Pixel Factory Image is needed for unit tests.

The test suite validates:

```text
metadata parsing
SHA-256 stability
partition discovery
missing metadata
missing images
product matching
required partition checks
empty image rejection
full validation
```

This keeps validation logic independent from download size and external infrastructure.

---

## Relationship with v0.6.0

v0.6.0 describes the device:

```text
serial
mode
product
slot
bootloader state
```

v0.6.1 describes the image:

```text
target product
partitions
hashes
metadata
```

Future compatibility validation will compare them:

```text
Device
   |
   +--------+
            |
            v
        Compatibility
            ^
            |
   +--------+
   |
Factory Image
```

---

## Future v0.6.2

The next logical version is:

```text
Build Compatibility Validation
```

It can compare:

```text
device product
image product

current build
target build

security patch level

bootloader requirements

rollback constraints
```

This should happen before provisioning-plan generation.

---

## Safety Boundary

v0.6.1 does not execute:

```text
fastboot flash
fastboot erase
fastboot format
fastboot flashing unlock
```

The Factory Image is treated as data.

The guiding principle remains:

```text
Inspect
   |
Validate
   |
Plan
   |
Apply later
```

---

## Key Learning

Provisioning input should be treated like any other external artifact.

A file existing on disk is not enough.

Reliable provisioning requires:

```text
identity
integrity
contents
compatibility
```

before mutation begins.