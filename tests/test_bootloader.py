import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LIB = ROOT / "scripts" / "lib" / "bootloader.sh"

SERIAL = "ABC123"

def make_fake_android_tools(
    tmp_path: Path,
    *,
    initial_state: str = "adb",
) -> tuple[dict[str, str], Path]:

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()

    state_file = tmp_path / "device-state"

    state_file.write_text(
        initial_state,
        encoding="utf-8",
    )

    # --------------------------------------------------
    # fake adb
    # --------------------------------------------------

    adb = bin_dir / "adb"

    adb.write_text(
        "#!/usr/bin/env bash\n"
        "\n"
        f'STATE_FILE="{state_file}"\n'
        f'SERIAL="{SERIAL}"\n'
        "\n"
        'state="$(cat "$STATE_FILE")"\n'
        "\n"
        'if [[ "$1" == "devices" ]]; then\n'
        '   echo "List of devices attached"\n'
        "\n"
        '   if [[ "$state" == "adb" ]]; then\n'
        '       printf "%s\\tdevice\\n" "$SERIAL"\n'
        "   fi\n"
        "\n"
        "   exit 0\n"
        "fi\n"
        "\n"
        'if [[ "$1" == "-s" '
        '&& "$2" == "$SERIAL" '
        '&& "$3" == "reboot" '
        '&& "$4" == "bootloader" ]]; then\n'
        "\n"
        '   echo "fastboot" > "$STATE_FILE"\n'
        "\n"
        "   exit 0\n"
        "fi\n"
        "\n"
        "exit 1\n",
        encoding="utf-8",
    )

    adb.chmod(0o755)

    # --------------------------------------------------
    # fake fastboot
    # --------------------------------------------------

    fastboot = bin_dir / "fastboot"

    fastboot.write_text(
        "#!/usr/bin/env bash\n"
        "\n"
        f'STATE_FILE="{state_file}"\n'
        f'SERIAL="{SERIAL}"\n'
        "\n"
        'state="$(cat "$STATE_FILE")"\n'
        "\n"
        'if [[ "$1" == "devices" ]]; then\n'
        "\n"
        '   if [[ "$state" == "fastboot" ]]; then\n'
        '       printf "%s\\tfastboot\\n" "$SERIAL"\n'
        "   fi\n"
        "\n"
        "   exit 0\n"
        "fi\n"
        "\n"
        'if [[ "$1" == "-s" '
        '&& "$2" == "$SERIAL" '
        '&& "$3" == "reboot" ]]; then\n'
        "\n"
        '   echo "adb" > "$STATE_FILE"\n'
        "\n"
        "   exit 0\n"
        "fi\n"
        "\n"
        "exit 1\n",
        encoding="utf-8",
    )

    fastboot.chmod(0o755)

    env = os.environ.copy()

    env["PATH"] = f"{bin_dir}:{env['PATH']}"

    return env, state_file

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

def test_adb_serial_ready(
    tmp_path: Path,
):
    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="adb"
    )

    result = run_bash(
        f'adb_serial_ready "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0

def test_adb_not_ready_in_fastboot(
    tmp_path: Path,
):

    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="fastboot",
    )

    result = run_bash(
        f'adb_serial_ready "{SERIAL}"',
        env=env,
    )

    assert result.returncode != 0

def test_fastbot_serial_ready(
    tmp_path: Path,
):

    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="fastboot",
    )

    result = run_bash(
        f'fastboot_serial_ready "{SERIAL}"',
        env=env,
    )

    assert result.returncode == 0

def test_reboot_to_bootloader_changes_state(
    tmp_path: Path,
):

    env, state_file = make_fake_android_tools(
        tmp_path,
        initial_state="adb",
    )

    before = run_bash(
        f'adb_serial_ready "{SERIAL}"',
        env=env,
    )

    assert before.returncode == 0

    transition = run_bash(
        f'reboot_to_bootloader "{SERIAL}"',
        env=env,
    )

    assert transition.returncode == 0

    assert state_file.read_text(encoding='utf-8').strip() == "fastboot"

    after = run_bash(
        f'fastboot_serial_ready "{SERIAL}"',
        env=env,
    )

    assert after.returncode == 0

def test_reboot_to_android_changes_state(
    tmp_path: Path,
):

    env, state_file = make_fake_android_tools(
        tmp_path,
        initial_state="fastboot",
    )

    before = run_bash(
        f'fastboot_serial_ready "{SERIAL}"',
        env=env,
    )

    assert before.returncode == 0

    transition = run_bash(
        f'reboot_to_android "{SERIAL}"',
        env=env,
    )

    assert transition.returncode == 0

    assert state_file.read_text(encoding="utf-8").strip() == "adb"

    after = run_bash(
        f'adb_serial_ready "{SERIAL}"',
        env=env,
    )

    assert after.returncode == 0

def test_wait_for_adb_success(
    tmp_path: Path,
):
    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="adb",
    )

    result = run_bash(
        f'wait_for_adb "{SERIAL}" 1',
        env=env,
    )

    assert result.returncode == 0

def test_wait_for_adb_timeout(
    tmp_path: Path,
):
    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="fastboot"
    )

    result = run_bash(
        f'wait_for_adb "{SERIAL}" 1',
        env=env,
    )

    assert result.returncode != 0

def test_wait_for_fastboot_success(
    tmp_path: Path,
):

    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="fastboot",
    )

    result = run_bash(
        f'wait_for_fastboot "{SERIAL}" 1',
        env=env,
    )

    assert result.returncode == 0

def test_wait_for_fastboot_timeout(
    tmp_path: Path,
):
    env, _ = make_fake_android_tools(
        tmp_path,
        initial_state="adb"
    )

    result = run_bash(
        f'wait_for_fastboot "{SERIAL}" 1',
        env=env,
    )

    assert result.returncode != 0

def test_full_adb_fastboot_adb_lifecycle(
    tmp_path: Path,
):
    env, state_file = make_fake_android_tools(
        tmp_path,
        initial_state="adb",
    )

    # Android / ADB

    assert run_bash(
        f'adb_serial_ready "{SERIAL}"',
        env=env,
    ).returncode == 0

    # ADB -> Fastboot

    assert run_bash(
        f'reboot_to_bootloader "{SERIAL}"',
        env=env,
    ).returncode == 0

    assert run_bash(
        f'wait_for_fastboot "{SERIAL}"',
        env=env,
    ).returncode == 0

    # Fastboot -> Android

    assert run_bash(
        f'reboot_to_android "{SERIAL}"',
        env=env,
    ).returncode == 0

    assert run_bash(
        f'wait_for_adb "{SERIAL}"',
        env=env,
    ).returncode == 0

    assert (
        state_file.read_text(
            encoding="utf-8"
        ).strip() == "adb" 
    )

def test_bootloader_cycle_entrypoint(
    tmp_path: Path,
):
    env, state_file = make_fake_android_tools(
        tmp_path,
        initial_state="adb",
    )

    script = ROOT / "scripts" / "bootloader_cycle.sh"

    result = subprocess.run(
        [
            "bash",
            str(script),
            SERIAL,
        ],
        env=env,
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )

    assert result.returncode == 0

    assert "Lifecycle PASSED" in result.stdout

    assert state_file.read_text(
        encoding='utf-8'
    ).strip() == "adb"
