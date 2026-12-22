from pathlib import Path

import pytest

from scripts.inspect_factory_image import (
    discover_partition_images,
    inspect_factory_image,
    parse_android_info,
    sha256_file,
)

from scripts.validate_factory_image import (
    image_partition_names,
    metadata_product,
    validate_factory_image,
    validate_non_empty_images,
    validate_product,
    validate_required_partitions,
)

ROOT = Path(__file__).resolve().parents[1]

FIXTURE = ROOT / "tests" / "fixtures" / "factory_image"

def test_parse_android_info():

    result = parse_android_info(FIXTURE / "android-info.txt")

    assert result["product product"] == "test_device"
    assert result["build-id"] == "TEST.2026.001"


def test_sha256_is_stable(
    tmp_path: Path
):
    image = tmp_path / "boot.img"

    image.write_text(b"boot-image")

    first = sha256_file(image)
    second = sha256_file(image)

    assert first == second
    assert len(first) == 64


def test_discover_partition_images():

    images = discover_partition_images(
        FIXTURE
    )

    names = {image.partition for image in images}

    assert names == {
        "boot",
        "vendor_boot",
        "vbmeta",            
    }


def test_factory_image_inventory():

    manifest = inspect_factory_image(
        FIXTURE
    )

    assert (manifest.metadata[
        "product product"
        ] 
        == "test_device"
    )

    assert len(
        manifest.partitions
    ) == 3


def test_partitions_hashes_are_recorded():

    manifest = inspect_factory_image(
        FIXTURE
    )

    for image in manifest.partitions:

        assert len(image.sha256) == 64

        assert image.size_bytes > 0


def test_missing_android_info_fails(
    tmp_path: Path,
):
    (tmp_path / "boot.img").write_text(
        b"boot"
    )

    with pytest.raises(
        ValueError,
        match="android-info.txt",
    ):
        inspect_factory_image(
            tmp_path
        )

def test_no_partition_images_fails(
    tmp_path: Path,
):
    (tmp_path / "android-info.txt").write_text(
        "product=test_device\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="No partition images",
    ):

        inspect_factory_image(
            tmp_path
        )

def test_metadata_product():

    manifest = inspect_factory_image(
        FIXTURE
    )

    assert metadata_product(
        manifest
    ) == "test_device"


def test_validate_matching_product():

    manifest = inspect_factory_image(
        FIXTURE
    )

    validate_product(
        manifest,
        "test_device"
    )

def test_validate_wrong_product_fails():

    manifest = inspect_factory_image(
        FIXTURE
    )

    with pytest.raises(
        ValueError,
        match="product mismatch",
    ):

        validate_product(
            manifest,
            "wrong_device",
        )


def test_required_partitions_exist():

    manifest = inspect_factory_image(
        FIXTURE
    )

    validate_required_partitions(
        manifest,
        (
            "boot",
            "vbmeta",
        ),
    )

def test_missing_required_partition_fails():

    manifest = inspect_factory_image(
        FIXTURE
    )

    with pytest.raises(
        ValueError,
        match="Missing required",
    ):

        validate_required_partitions(
            manifest,
            (
                "boot",
                "system",
            ),
        )


def test_partition_names():

    manifest = inspect_factory_image(
        FIXTURE
    )

    assert image_partition_names(manifest) == {
        "boot",
        "vendor_boot",
        "vbmeta",
    }

def test_empty_partition_fails(
    tmp_path: Path,
):
    (tmp_path / "android-info.txt").write_text(
        "require product=test_device\n",
        encoding="utf-8",
    )

    (tmp_path / "boot.img").write_text(
        b""
    )

    manifest = inspect_factory_image(
        tmp_path
    )

    with pytest.faises(
        ValueError,
        match="Empty partition",
    ):

        validate_non_empty_images(manifest)

def test_full_factory_image_validation():

    manifest = inspect_factory_image(
        FIXTURE
    )

    result = validate_factory_image(
        manifest,
        expected_product="test_device",
        required_partitions=(
            "boot",
            "vbmeta",
        ),
    )

    assert result.actual_product == "test_device"
    assert result.required_partitions == (
        "boot",
        "vbmeta",
    )