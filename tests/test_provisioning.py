import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LIB = ROOT / "scripts" / "lib" / "provisioning.sh"

SERIAL = "ABC123"

def make_fake_tools(
    tmp_path: Path,
    *,
    state: str = "adb",
    product: str = "test_device",
    slot: str = "a",
    unlocked: str = "no",
) -> dict[str, str]:

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    state_file = tmp_path / "device-state"

    state_file.write_text(
        state,
        encoding="utf-8"
    )

    # ----------------------------------------------
    # fake adb
    # ----------------------------------------------

    adb = bin_dir / "adb"

    adb.write_text(
        "#!/usr/bin/env bash\n"
        "\n"
        f'SERIAL="{SERIAL}"\n'
        f'STATE_FILE="{state_file}"\n'
        "\n"
        'state="$(cat "$STATE_FILE")"\n'
        '\n'
        'if [[ "$1" == "devices" ]]; then\n'
        '   echo "List of devices attached"\n'
        "\n"
        '   if [[ "$state" == "adb" ]]; then\n'
        '       printf "%s\\tdevice\\n"  "$SERIAL"\n'
        "   fi\n"
        "   exit 0\n"
        "fi\n"
        "\n"
        "exit 1\n",
        encoding="utf-8"
    )

    adb.chmod(0o755)

    # ----------------------------------------------
    # fake fastboot
    # ----------------------------------------------

    fastboot = bin_dir / "fastboot"

    fastboot.write_text(
        "#!/usr/bin/env bash\n"
        "\n"
        f'SERIAL="{SERIAL}"\n'
        f'STATE_FILE="{state_file}"\n'
        "\n"
        'state="$(cat "$STATE_FILE")"\n'
        "\n"
        'if [[ "$1" == "devices" ]]; then\n'
        '   if [[ "$state" == "fastboot" ]]; then\n'
        '       printf "%s\\tfastboot\\n" "$SERIAL"\n'
        "   fi\n"
        "\n"
        "   exit 0\n"
        "fi\n"
        "\n"
        'if [[ "$1" == "-s" '
        '&& "$2" == "$SERIAL" '
        '&& "$3" == "getvar" ]]; then\n'
        "\n"
        '   case "$4" in\n'
        "\n"
        '       product)\n'
        f'          echo "product: {product}" >&2\n'
        "       ;;\n"
        '       current-slot)\n'
        f'          echo "current-slot: {slot}" >&2\n'
        "       ;;\n"
        "\n"
        '       unlocked)\n'
        f'          echo "unlocked: {unlocked}" >&2\n'
        "       ;;\n"
        "\n"
        "   esac\n"
        "\n"
        "   exit 0\n"
        "fi\n"
        "\n",
        encoding='utf-8',
    )

    fastboot.chmod(0o755)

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


def test_detect_android_mode(
    tmp_path: Path,
):

    env = make_fake_tools(
        tmp_path,
        state="adb"
    )

    result = run_bash(
        f'detect_provisioning_mode "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "android"

def test_detect_fastboot_mode(
    tmp_path: Path,
):
    env = make_fake_tools(
        tmp_path,
        state="fastboot",
    )

    result = run_bash(
        f'detect_provisioning_mode "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "fastboot"


def test_unknown_mode_fails(
    tmp_path: Path
):
    env = make_fake_tools(
        tmp_path,
        state="missing",
    )

    result = run_bash(
        f'detect_provisioning_mode "{SERIAL}"',
        env=env,
    )

    assert result.returncode != 0
    assert result.stdout.strip() == "unknown"

def test_fastboot_product(
    tmp_path: Path,
):

    env = make_fake_tools(
        tmp_path,
        state="fastboot",
        product="test_device",
    )

    result = run_bash(
        f'fastboot_product "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "test_device"


def test_fastboot_current_slot(
    tmp_path: Path,
):

    env = make_fake_tools(
        tmp_path,
        state="fastboot",
        slot="b",
    )

    result = run_bash(
        f'fastboot_current_slot "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "b"


def test_fastboot_unlocked_yes(
    tmp_path: Path,
):

    env = make_fake_tools(
        tmp_path,
        state="fastboot",
        unlocked="yes",
    )

    result = run_bash(
        f'fastboot_is_unlocked "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0

def test_fastboot_unlocked_no(
    tmp_path: Path
):

    env = make_fake_tools(
        tmp_path,
        state="fastboot",
        unlocked="no",
    )

    result = run_bash(
        f'fastboot_is_unlocked "{SERIAL}"',
        env=env,
    )

    assert result.returncode != 0