"""Opt-in read-only smoke test against an already launched Cuttlefish."""

import os
import subprocess
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.integration
@pytest.mark.skipif(
    os.environ.get("CF_RUN_INTEGRATION") != "1",
    reason="Opt in on a real Cuttlefish Ubuntu host",
)
def test_actual_cuttlefish_boot():
    cvd = os.environ.get("CF_CVD_BIN", "/usr/bin/cvd")
    fleet = subprocess.run(
        [cvd, "fleet"], check=True, capture_output=True, text=True, timeout=30
    )

    serial = subprocess.run(
        ["python3", str(PROJECT_ROOT / "scripts/lib/cuttlefish_fleet.py"), "serial"],
        input=fleet.stdout,
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    ).stdout.strip()

    adb = os.environ["CF_ADB_BIN"]

    expected_sdk = os.environ.get("CF_EXPECTED_SDK", "36")

    subprocess.run(
        [
            "bash",
            str(PROJECT_ROOT / "scripts/common/wait_for_boot.sh"),
            adb,
            serial,
            "30",
            expected_sdk,
        ],
        check=True,
        timeout=40,
    )

    for prop in ("ro.build.fingerprint", "ro.product.cpu.abi"):
        value = subprocess.check_output(
            [adb, "-s", serial, "shell", "getprop", prop], text=True, timeout=10
        ).strip()
        assert value
