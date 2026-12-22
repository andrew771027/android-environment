#!/usr/bin/env python3

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from zipfile import Zipfile

from inspect_factory_image import FactoryImageManifest, inspect_factory_image

DEFAULT_REQUIRED_PARTITIONS = (
    "boot",
    "vbmeta",
)

@dataclass(frozen=True)
class ValidationResult:
    expected_product: str
    actual_product: str | None
    required_partitions: tuple[str, ...]

def image_partition_names(
        manifest: FactoryImageManifest,
) -> set[str]:

    return {
        image.partition for image in manifest.partitions
    }


def metadata_product(
    manifest: FactoryImageManifest,
) -> str | None:

    # Our teaching fixture:
    #
    # require product=test_device
    #
    # Stored by parse_android_info as:
    #
    # "require product": "test_device"

    return manifest.metadata.get(
        "require product"
    )

def validate_product(
    manifest: FactoryImageManifest,
    expected_product: str,
) -> None:

    actual = metadata_product(manifest)

    if actual is None:

        raise ValueError(
            "Factory Image does not declare require product"
        )

    if actual != expected_product:

        raise ValueError(
            "Factory Image product mismatch: "
            f"expected={expected_product}, "
            f"actual={actual}"
        )

def validate_required_partitions(
    manifest: FactoryImageManifest,
    required: tuple[str, ...],
) -> None:

    available = image_partition_names(manifest)

    missing = [
        partition 
        for partition in required
        if partition not in available
    ]

    if missing:

        raise ValueError(
            "Missing required partition image: "
            + ", ".join(missing)
        )


def validate_non_empty_images(
    manifest: FactoryImageManifest,
) -> None:

    empty = [
        image.partition
        for image in manifest.partitions
        if image.size_bytes <= 0
    ]

    if empty:

        raise ValueError(
            "Empty partition images: "
            + ", ".join(empty)
        )

def validate_factory_image(
    manifest: FactoryImageManifest,
    *,
    expected_product: str,
    required_partitions: tuple[str, ...] = (
        DEFAULT_REQUIRED_PARTITIONS
    ),
) -> ValidationResult:

    validate_product(
        manifest,
        expected_product,
    )

    validate_required_partitions(
        manifest,
        required_partitions,
    )

    validate_non_empty_images(
        manifest
    )

    return ValidationResult(
        expected_product=expected_product,
        actual_product=metadata_product(manifest),
        required_partitions=required_partitions,
    )

def main() -> int:

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "directory",
        type=Path,
    )

    parser.add_argument(
        "--expected-product",
        required=True,
    )

    parser.add_argument(
        "--require-partition",
        action="append",
        default=[],
    )

    args = parser.parse_args()

    try:

        manifest = inspect_factory_image(
            args.directory
        )

        required = tuple(
            args.require_partition
        )

        if not required:
            required = (
                DEFAULT_REQUIRED_PARTITIONS
            )

        result = validate_factory_image(
            manifest,
            expected_product=(
                args.expected_product,
            ),
            required_partitions=required,
        )

    except ValueError as error:

        print(
            f"[ERROR] {error}"
        )

        return 1

    print(
        "=========================================="
    )
    print(
        " Factory Image Validation PASSED"
    )
    print(
        "=========================================="
    )
    print()

    print(
        f"Expected product: "
        f"{result.expected_product}"
    )

    print(
        f"Image product:    "
        f"{result.actual_product}"
    )

    print(
        "Required partitions:"
    )

    for partition in (
        result.required_partitions
    ):
        print(
            f"  - {partition}"
        )

    return 0

if __name__ == "__main__":
    raise SystemExit(main())