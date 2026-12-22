# Android Environment v0.6.1 — Factory Image Inspection & Validation

## Quick start

Run from the repository root with Python 3.11+ on PATH as `python`. No SDK or device is needed. Both commands default to the fixture below.

```bash
make factory-image-inspect
make factory-image-validate
```

Pass `IMAGE_DIR=/path/to/images` to both commands and `PRODUCT=example_device` to validation for your own files. Choose the directory directly containing `android-info.txt` and `*.img`. Neither command extracts archives, searches subdirectories, executes vendor scripts or flashes a device.

Validation uses the caller's expected product. It does not query [device preflight](./provisioning-fundation.md), verify a trusted digest or signature, or establish that a build is safe to flash.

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

The [inspector](../scripts/inspect_factory_image.py) skips blank lines, comments and lines without `=`, then splits each remaining line at the first `=`. Later values replace earlier ones for the same trimmed key. Partition names come from filenames without the final `.img`.

Text output shows the first 12 hexadecimal characters of each digest. For full hashes and filenames, use JSON.

```bash
python -m scripts.inspect_factory_image tests/fixtures/factory_image --json
```

| JSON field | Value |
| --- | --- |
| `directory` | Resolved absolute input path |
| `metadata` | Parsed key/value pairs |
| `partitions` | Entries sorted by path, each containing `partition`, `file`, `size_bytes` and `sha256` |

Inspection fails if the path is missing, is not a directory, lacks `android-info.txt` or contains no matching images. Empty images can still appear in the inventory.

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

The [validator](../scripts/validate_factory_image.py) builds a fresh inventory and checks these rules in order.

1. The metadata key `require product` must exactly match `PRODUCT` (default `test_device`). A plain `product` key is insufficient.
2. Both `boot` and `vbmeta` are required by default.
3. Every discovered image must contain at least one byte, including optional partitions.

Use module invocation from the repository root for a custom list. Supplying one or more `--require-partition` options replaces the defaults. This example makes `vbmeta` optional.

```bash
python -m scripts.validate_factory_image tests/fixtures/factory_image \
  --expected-product test_device \
  --require-partition boot --require-partition vendor_boot
```

The Python CLI returns 0 on success and 1 for a failed validation rule. For example, `--expected-product wrong` on the fixture reports `expected=wrong, actual=test_device`. Make can return a different nonzero status for a failed recipe.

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

v0.6.0 reports the serial and mode. The remaining fields are queried only in Fastboot.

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
