import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def make_fake_adb(
    tmp_path: Path,
    devices: list[tuple[str, str]],
)-> dict[str, str]:

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    adb = bin_dir / "adb"

    device_lins = "".join(
        f'printf "{serial}\\t{state}\\n"\n'
        for serial, state in devices
    )

    adb.write_text(
        "#!/usr/bin/env bash\n"
        "\n"
        'if [[ "$1" == "devices" ]]; then\n'
        '   echo "List of devices attached"\n'
        f"  {device_lines}"
        "   exit 0\n"
        "fi\n"
        "\n"
        "exit 1\n",
        encoding="utf-8",
    )

    adb.chmod(0o755)

    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}:{env}['PATH']"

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

def test_inventory_contains_physical_device(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
        ],
    )

    result = run_bash(
        "inventory_with_type",
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "ABC123\tphysical\tdevice"

def test_inventory_keeps_offline_state(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "offline"),
        ],
    )

    result = run_bash(
        "inventory_with_type",
        env=env,
    )

    assert "ABC123\tphysical\toffline" in result.stdout

def test_inventory_keeps_unauthorized_state(
    tmp_path: Path,
): 

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "unauthorized"),
        ]
    )

    result = run_bash(
        "inventory_with_type",
        env=env,
    )

    assert "ABC123\tphysical\tunauthorized" in result.stdout

def test_auto_select_exactly_one_ready_device(
    tmp_path: Path
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
        ],
    )

    result = run_bash(
        "select_device_deterministically",
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "ABC123"

def test_offline_device_is_not_auto_selected(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "offline"),
        ],
    )

    result = run_bash(
        "select_device_deterministically",
        env=env,
    )

    assert result.returncode == 5

def test_multiple_ready_devices_are_ambiguous(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
            ("DEF456", "device"),
        ],
    )

    result = run_bash(
        "select_device_deterministically",
        env=env,
    )

    assert result.returncode == 6

def test_explicit_serial_selects_expected_device(
    tmp_path: Path
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
            ("DEF456", "device"),
        ],
    )

    result = run_bash(
        (
            "select_device_deterministically "
            "'DEF456'"
        ),
        env=env,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "DEF456"

def test_expected_serial_missing_fails(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("DEF456", "device"),
        ],
    )

    result = run_bash(
        (
            "select_device_deterministically "
            "'ABC123'"
        ),
        env=env,
    )

    assert result.returncode == 3

def test_expected_serial_offline_fails(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "offline"),
        ],
    )

    result = run_bash(
        (
            "select_device_deterministically "
            "'ABC123'"
        ),
        env=env,
    )

    assert result.returncode == 4

def test_cli_and_environment_serial_collision(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
            ("DEF456", "device"),
        ],
    )

    env["DEVICE_SERIAL"] = "ABC123"

    result = run_bash(
        (
            'resolve_requested_serial '
            '"ABC123"'
        ),
        env=env,
    )

    assert result.returncode == 0
    
    assert result.stdout.strip() == "ABC123"

def test_physical_and_emulator_are_bot_candidates(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
            ("emulator-5554", "device"),
        ],
    )

    result = run_bash(
        "select_device_deterministically",
        env=env,
    )

    assert result.returncode == 6

def test_select_device_entrypoint_rejects_collision(
    tmp_path: Path,
):

    env = make_fake_adb(
        tmp_path,
        [
            ("ABC123", "device"),
            ("DEF456", "device"),
        ],
    )

    script = ROOT / "scripts" / "select_device.sh"

    result = subprocess.run(
        [
            "bash",
            str(script),
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )

    assert result.returncode == 6

    assert "Multiple READY Android devices" in result.stderr