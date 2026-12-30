import io
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

from scripts.lib import cuttlefish_artifacts as artifacts
from scripts.lib import cuttlefish_fleet as fleet

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WAIT_FOR_BOOT = PROJECT_ROOT / "scripts" / "common" / "wait_for_boot.sh"

requires_linux = pytest.mark.skipif(
    sys.platform != "linux", reason="Staging requires GNU tar and mv"
)


def write_image(image: Path, names: tuple[str, ...]) -> None:
    with zipfile.ZipFile(image, "w") as archive:
        for name in names:
            archive.writestr(name, b"fake-image-" + name.encode())


@pytest.fixture
def deployment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    host = tmp_path / "cvd-host_package.tar.gz"
    image = tmp_path / "aosp_cf_x86_64_phone-img-12345.zip"

    with tarfile.open(host, "w:gz") as archive:
        for name in ("bin/assemble_cvd", "bin/run_cvd", "bin/adb"):
            contents = b"#!/bin/sh\nexit 0\n"
            info = tarfile.TarInfo(name)
            info.size = len(contents)
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(contents))

    write_image(image, ("boot.img", "super.img", "userdata.img"))
    monkeypatch.setenv("CF_BUILD_ID", "12345")
    monkeypatch.setenv("CF_WORKSPACE", str(tmp_path / "work"))
    monkeypatch.setenv("CF_HOST_TAR", str(host))
    monkeypatch.setenv("CF_IMAGE_ZIP", str(image))
    monkeypatch.setenv("CF_HOST_SHA256", artifacts.sha(host))
    monkeypatch.setenv("CF_IMAGE_SHA256", artifacts.sha(image))

    return tmp_path / "work" / "instances" / "12345"


def test_validate(deployment: Path):
    manifest, _, _ = artifacts.validate()
    assert set(manifest["image_sha256"]) == {"boot.img", "super.img", "userdata.img"}


@requires_linux
def test_validate_and_stage(deployment: Path):
    artifacts.stage()
    artifacts.verify_existing()
    assert (deployment / ".cf-deployment.json").is_file()


@pytest.mark.parametrize(
    "key,value,message",
    [
        ("CF_IMAGE_SHA256", "0" * 64, "SHA-256 mismatch"),
        ("CF_BUILD_ID", "999", "build ID mismatch"),
    ],
)
def test_invalid_build_inputs(
    deployment: Path, monkeypatch: pytest.MonkeyPatch, key, value, message
):
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=message):
        artifacts.validate()


@pytest.mark.parametrize(
    "names,message",
    [
        (("boot.img", "userdata.img"), "super.img"),
        ((*artifacts.REQUIRED, "../escape"), "Unsafe archive path"),
    ],
)
def test_invalid_image_members(deployment: Path, monkeypatch: pytest.MonkeyPatch, names, message):
    image = Path(os.environ["CF_IMAGE_ZIP"])
    write_image(image, names)
    monkeypatch.setenv("CF_IMAGE_SHA256", artifacts.sha(image))
    with pytest.raises(ValueError, match=message):
        artifacts.validate()


@requires_linux
def test_no_overwrite(deployment: Path):
    artifacts.stage()
    with pytest.raises(ValueError, match="already exists"):
        artifacts.stage()


@requires_linux
def test_mutated_super_image(deployment: Path):
    artifacts.stage()
    (deployment / "super.img").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Extracted image mismatch"):
        artifacts.verify_existing()


def test_missing_host_executable(deployment: Path, monkeypatch: pytest.MonkeyPatch):
    host = Path(os.environ["CF_HOST_TAR"])
    with tarfile.open(host, "w:gz"):
        pass
    monkeypatch.setenv("CF_HOST_SHA256", artifacts.sha(host))
    with pytest.raises(ValueError, match="Missing host artifact"):
        artifacts.validate()


def test_corrupt_image_archive_even_with_matching_hash(
    deployment: Path, monkeypatch: pytest.MonkeyPatch
):
    image = Path(os.environ["CF_IMAGE_ZIP"])
    image.write_bytes(b"corrupt zip")
    monkeypatch.setenv("CF_IMAGE_SHA256", artifacts.sha(image))
    with pytest.raises(zipfile.BadZipFile):
        artifacts.validate()


def test_empty_fleet():
    assert fleet.select({"groups": []}, "empty") == ""


def test_existing_group_blocks_create():
    with pytest.raises(ValueError, match="Existing CVD"):
        fleet.select({"groups": [{}]}, "empty")


def test_fleet_serial():
    data = {"groups": [{"instances": [{"adb_port": 6522}]}]}
    assert fleet.select(data, "serial") == "127.0.0.1:6522"


@pytest.mark.parametrize("groups", [[], [{"instances": [{}, {}]}], [{}, {}]])
def test_ambiguous_fleet(groups):
    with pytest.raises(ValueError):
        fleet.select({"groups": groups}, "serial")


@pytest.mark.parametrize("instance", [{}, {"adb_port": 0}, {"adb_port": True}, {"adb_port": "bad"}])
def test_missing_or_invalid_port(instance):
    with pytest.raises((KeyError, ValueError)):
        fleet.select({"groups": [{"instances": [instance]}]}, "serial")


def make_fake_command(directory: Path, name: str, content: str) -> Path:
    command = directory / name
    command.write_text(content, encoding="utf-8")
    command.chmod(0o755)
    return command


def run_fake_boot(
    tmp_path: Path, *, state="device", boot="1", sdk="36", pm="package:/system/framework", timeout=2
) -> subprocess.CompletedProcess[str]:
    # Fake ADB returns immediately. The boot loop enforces its own deadline.
    if shutil.which("timeout") is None:
        make_fake_command(tmp_path, "timeout", '#!/bin/sh\nshift\nexec "$@"\n')
    adb = make_fake_command(
        tmp_path,
        "adb",
        """#!/bin/bash
[[ "$1" == -s && "$2" == 127.0.0.1:6522 ]] || exit 99
case "$3 $4 ${5:-}" in
  "get-state  ") echo "$FAKE_STATE";;
  "shell getprop sys.boot_completed") echo "$FAKE_BOOT";;
  "shell getprop ro.build.version.sdk") echo "$FAKE_SDK";;
  "shell pm path") echo "$FAKE_PM";;
  *) exit 99;;
esac
""",
    )
    env = os.environ.copy()
    env.update(
        PATH=f"{tmp_path}:{env['PATH']}", FAKE_STATE=state, FAKE_BOOT=boot, FAKE_SDK=sdk, FAKE_PM=pm
    )
    return subprocess.run(
        ["bash", str(WAIT_FOR_BOOT), str(adb), "127.0.0.1:6522", str(timeout), "36"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=8,
    )


def test_ready(tmp_path: Path):
    result = run_fake_boot(tmp_path)
    assert result.returncode == 0, result.stderr
    assert "READY serial=127.0.0.1:6522 sdk=36" in result.stdout


@pytest.mark.parametrize(
    "options,message",
    [
        ({"state": "offline", "timeout": 1}, "BOOT_TIMEOUT"),
        ({"boot": "0", "timeout": 1}, "BOOT_TIMEOUT"),
        ({"sdk": "37"}, "SDK mismatch"),
        ({"pm": ""}, "Package Manager"),
    ],
)
def test_boot_failure(tmp_path: Path, options, message):
    result = run_fake_boot(tmp_path, **options)
    assert result.returncode != 0
    assert message in result.stderr
