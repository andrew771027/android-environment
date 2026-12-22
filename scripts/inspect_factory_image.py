#!/usr/bin/env python3

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from zipfile import Zipfile

@dataclass(frozen=True)
class PartitionImage:
    name: str
    file: str
    file_bytes: int
    sha256: str


@dataclass(frozen=True)
class FactoryImageManifest:
    archive: str
    android_info: dict[str, str]
    partitions: list[PartitionImage]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024), b"",
        ):
    
            digest.update(chunk)
    
    return digest.hexdigest()


def parse_android_info(path: Path,) -> dict[str, str]:

    result: dict[str, str] = {}

    for raw_line in path.read_text(encoding="utf-8").splitlines():

        line = raw_line.strip()

        if not line or line.startswith("#"):
            continue

        if "=" not in line:
            continue

        key, value = line.split("=", 1)

        result[key.strip()] = value.strip()

    return result

def discover_partition_images(
    directory: Path,
) -> list[PartitionImage]:

    result: list[PartitionImage] = []

    for image in sorted(directory.glob("*.img")):

        result.append(
            PartitionImage(
                name=image.stem,
                file=image.name,
                size_bytes=image.stat().st_size,
                sha256=sha256_file(image),
            )
        )

    return result

def inspect_factory_image(directory: Path) -> FactoryImageManifest:

    if not directory.exists():
        raise ValueError(
            f"Factory Image directory does not exist: {directory}"
        )

    if not directory.is_dir():
        raise ValueError(
            f"Factory Image path is not a directory: {directory}"
        )

    android_info_path = directory / "android-info.txt"

    if not android_info_path.exists():
        raise ValueError(
            "android-info.txt is missing"
        )

    metadata = parse_android_info(
        directory
        / "android-info.txt"
    )

    partitions = (
        discover_partition_images(
            directory
        )
    )

    if not partitions:
        raise ValueError(
            "No partition images found"
        )

    return FactoryImageManifest(
        directory=str(
            directory.resolve()
        ),
        metadata=metadata,
        partitions=partitions,
    )


def print_human(
    manifest: FactoryImageManifest,
) -> None:

    print(
        "=========================================="
    )
    print(
        " Factory Image Inspection"
    )
    print(
        "=========================================="
    )
    print()

    print(
        f"Directory: {manifest.directory}"
    )

    print()
    print("Metadata:")

    for key, value in (
        manifest.metadata.items()
    ):
        print(
            f"  {key}: {value}"
        )

    print()
    print("Partition Images:")

    for image in manifest.partitions:

        print(
            f"  {image.partition:<20} "
            f"{image.size_bytes:>12} bytes "
            f"{image.sha256[:12]}..."
        )


def main() -> int:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "directory",
        type=Path,
    )

    parser.add_argument(
        "--json",
        action="store_true",
    )

    args = parser.parse_args()

    try:

        manifest = (
            inspect_factory_image(args.directory)
        )

    except ValueError as error:

        print(f"[ERROR] {error}")

        return 1

    if args.json:
        print(
            json.dumps(
                asdict(manifest),
                indent=2,
            )
        )

    else:

        print_human(manifest)
        
    return 0

if __name__ == "__main__":
    raise SystemExit(main())