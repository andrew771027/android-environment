import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LIB = ROOT / "scripts" / "lib" / "capabilities.sh"

SERIAL = "ABC123"

def make_fake_adb(
    tmp_path: Path,
    *,
    features: list[str] | None = None,
) -> dict[str, str]:

    features = features or []

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    adb = bin_dir / "adb"

    feature_lines = "".join(
        f'echo "feature:{feature}"\n'
        for feature in features
    )

    adb.write_text(
        "#!/usr/bin/env bash\n"
        "\n"
        'if [[ "$1" == "-s" '
        f'&& "$2" == "{SERIAL}" '
        '&& "$3" == "shell" ]]; then\n'
        "\n"
        '   if [[ "$4" == "getprop" ]]; then\n'
        "\n"
        '        case "$5" in\n'
        '            ro.product.manufacturer)\n'
        '                echo "Google"\n'
        '                ;;\n'
        '            ro.product.model)\n'
        '                echo "Pixel Test"\n'
        '                ;;\n'
        '            ro.product.name)\n'
        '                echo "test_product"\n'
        '                ;;\n'
        '            ro.product.device)\n'
        '                echo "test_device"\n'
        '                ;;\n'
        '            ro.build.version.release)\n'
        '                echo "16"\n'
        '                ;;\n'
        '            ro.build.version.sdk)\n'
        '                echo "36"\n'
        '                ;;\n'
        '            ro.product.cpu.abilist)\n'
        '                echo "arm64-v8a,armeabi-v7a"\n'
        '                ;;\n'
        '        esac\n'
        "\n"
        "        exit 0\n"
        "    fi\n"
        "\n"
        '    if [[ "$4" == "pm" '
        '&& "$5" == "list" '
        '&& "$6" == "features" ]]; then\n'
        "\n"
        f"        {feature_lines}"
        "\n"
        "        exit 0\n"
        "    fi\n"
        "\n"
        '    if [[ "$4" == "wm" '
        '&& "$5" == "size" ]]; then\n'
        '        echo "Physical size: 1080x2424"\n'
        "        exit 0\n"
        "    fi\n"
        "\n"
        '    if [[ "$4" == "wm" '
        '&& "$5" == "density" ]]; then\n'
        '        echo "Physical density: 420"\n'
        "        exit 0\n"
        "    fi\n"
        "\n"
        "fi\n"
        "\n"
        "exit 1\n",
        encoding="utf-8",
    )

    adb.chmod(0o755)

    env = os.environ.copy()

    env["PATH"] = f"{bin_dir}:{env['PATH']}"

    return env


def run_bash(
    command: str,
    *,
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:

    return subprocess.run(
        [
            "bash",
            "-c",
            f'source "{LIB}"; {command}',
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )

def test_manufacturer(
    tmp_path: Path,
):

    env = make_fake_adb(tmp_path)

    result = run_bash(
        f'capability_manufacturer "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "Google"

def test_model(
    tmp_path: Path,
):

    env = make_fake_adb(tmp_path)

    result = run_bash(
        f'capability_model "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "Pixel Test"


def test_sdk_level(
    tmp_path: Path,
):

    env = make_fake_adb(tmp_path)

    result = run_bash(
        f'capability_sdk_level "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "36"

def test_abi_list(
    tmp_path: Path,
):

    env = make_fake_adb(tmp_path)

    result = run_bash(
        f'capability_abi_list "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "arm64-v8a,armeabi-v7a"

def test_physical_device_type(
    tmp_path: Path,
):

    env = make_fake_adb(tmp_path)

    result = run_bash(
        'capability_target_type "ABC123"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "physical"

def test_emulator_device_type(
    tmp_path: Path,
):

    env = make_fake_adb(tmp_path)

    result = run_bash(
        'capability_target_type "emulator-5554"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "emulator"

def test_camera_capability_present(
    tmp_path: Path,
):
    env = make_fake_adb(
        tmp_path,
        features=[
            "android.hardware.camera",
            "android.hardware.location.gps",
        ],
    )

    result = run_bash(
        (
            f'capability_has_feature '
            f'"{SERIAL}" '
            '"android.hardware.camera"'
        ),
        env=env,
    )

    assert result.returncode == 0


def test_nfc_capability_missing(
    tmp_path: Path,
):
    env = make_fake_adb(
        tmp_path,
        features=[
            "android.hardware.camera",
        ],
    )

    result = run_bash(
        (
            f'capability_has_feature '
            f'"{SERIAL}" '
            '"android.hardware.nfc"'
        ),
        env=env,
    )

    assert result.returncode != 0


def test_display_size(
    tmp_path: Path,
):
    env = make_fake_adb(
        tmp_path,
    )

    result = run_bash(
        f'capability_display_size "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "1080x2424"

def test_display_density(
    tmp_path: Path,
):
    env = make_fake_adb(
        tmp_path,
    )

    result = run_bash(
        f'capability_display_density "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "420"

def test_feature_inventory(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        features=[
            "android.hardware.camera",
            "android.hardware.nfc",
        ],
    )

    result = run_bash(
        f'capability_features "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "android.hardware.camera",
        "android.hardware.nfc",
    ]