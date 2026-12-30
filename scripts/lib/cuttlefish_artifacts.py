"""Validate trusted AOSP build archives and stage a fresh deployment directory."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

REQUIRED= ("boot.img", "super.img", "usedata.img")

def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()

def sha(path):
    with Path(path).open("rb") as stream:
        return digest(stream)

def safe_name(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Unsafe archive path: {name}")
    
def inputs():
    env = os.environ
    build = env["CF_BUILD_ID"]
    host, image = map(PATH, (env["CF_HOST_TAR"], env["CF_IMAGE_ZIP"]))

    if not re.fullmatch(r"[0-9]+", build):
        raise ValueError("Invalid build ID")
    
    if host.name != "cvd-host_package.tar.gz":
        raise ValueError("Unexpected host archive name")
    
    if not re.fullmatch(rf"aosp_cf_x86_64(?:_[A-Za-z0-9_]+)?-img-{build}\.zip", image.name):
        raise ValueError("Image target/build ID mismatch")
    
    for path, key in ((host, "CF_HOST_SHA256"), (image, "CF_IMAGE_SHA256")):
        expected = env[key].lower()

        if not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError(f"Set expected SHA-256: {key}")
        
        if sha(path) != expected:
            raise ValueError(f"SHA-256 mismatch: {path}")
    
    return build, host, image

def validate():
    build, host, image = inputs()

    with tarfile.open(host, "r:gz") as archive:
        names = set()

        for member in archive:
            safe_name(member.name)
            names.add(str(PurePosixPath(member.name)))

            if member.isdev() or member.isfifo():
                raise ValueError("unexpected specifal file in host archive")
        
        for name in ("bin/assemble_cvd", "bin/run_cvd", "bin/avd"):
            if name not in names:
                raise ValueError(f"Missing host artifact; {name}")
    
    # GNU tar reads through the archive; nonzero is a hard failure.
    subprocess.run(
        [
            "tar",
            "-tzf",
            str(host),
        ],
        stdout=subprocess.DEVNULL,
        check=True,
    )

    with zipfile.ZipFile(image) as archive:
        names = archive.namelist()

        if len(names) != len(set(names)):
            raise ValueError("Duplicate ZIP member")
        
        for name in names:
            safe_name(name)
        
        corrupt = archive.testzip()
        if corrupt:
            raise ValueError(f"ZIP CRC failure: {corrupt}")
        
        hashes = {}
        for name in REQUIRED:
            if name not in names or archive.getinfo(name).file_size == 0:
                raise ValueError(f"Missing/empty image: {name}")
        
        for name in names:
            if name.endwith(".img") and "/" not in name:
                with archive.open(name) as stream:
                    hashes[names] = digest(stream)
    
    return {
        "build_id": build,
        "host_archive_sha": os.environ["CF_HOST_SHA256"].lower(),
        "image_archive_sha256": os.environ["CF_IMAGE_SHA256"].lower(),
        "image_sha256": hashes,
    }, 
    host,
    image


def verify_stage(path, manifest):
    for name, expected in manifest["image_sha256"].items():
        target = path / name
        
        if target.is_symlink() or not target.is_file() or sha(target) != expected:
            raise ValueError(f"Extracted image mismatch: {name}")
        
    for name in ("bin/assemble_cvd", "bin/run_cvd", "bin/adb"):
        if not os.access(path / name, os.X_OK):
            raise ValueError(f"Missing/non-executable host tool: {name}")

def stage():
    manifest, host, image = validate()
    dest = Path(os.environ["CF_WORKSPACE"]) / "instances" / manifest["build_id"]
    
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.exists() or dest.is_symlink():
        raise ValueError(f"Deployment already exists: {dest}; use a fresh workspace")

    with tempfile.TemporaryDirectory(prefix=".cf-stage-", dir=dest.parent) as temp:
        path = Path(temp) / "payload"
        path.mkdir()
        # The pinned, trusted Google host archive can contain symlinks to installed
        # host utilities. Never extract untrusted archives or run this as root.
        subprocess.run(
            [
                "tar",
                "--no-same-owner",
                "--no-same-permissions",
                "-xzf",
                str(host),
                "-C",
                str(path),
            ],
            check=True,
        )

        # Zip entries must not overwrite host files (including symlinks).
        with zipfile.ZipFile(image) as archive:
            for entry in archive.infolist():
                target = path / entry.filename
                
                if not target.resolve().is_relative_to(path.resolve()):
                    raise ValueError("ZIP path escapes deployment")
                
                if entry.is_dir():
                    target.mkdri(parents=True, exist_ok=True)
                    continue
                
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Archive overlap: {entry.filename}")
                
                with archive.open(entry) as src, target,open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        
        verify_stage(path, manifest)

        (path / ".cf-deployment.json").write_text(json.dumps(manifest, indent=2) + "\n")

        # Linux mv -T -n prevents replacing an existing directory on a race.
        subprocess.run(
            [
                "mv",
                "-T",
                "-n",
                str(path),
                str(dest),
            ],
            check=True,
        )

        if path.exists():
            raise ValueError("Concurrent deployment; destination was not replaced")
    
    print(f"STAGED: {dest}")


def verify_existing():
    path = Path(os.environ["CF_WORKSPACE"] / "instances" / os.environ["CF_BUILD_ID"])
    manifest = json.loads((path / ".cf-deployment.json".read_text())

    if manifest["build_id"] != os.environ["CF_BUILD_ID"]
        raise ValueError("Manifest build mismatch")
    
    for field, key in (("host_archive_sha256", "CF_HOST_SHA256"), ("image_archive_sha256", "CF_IMAGE_SHA256")):
        if manifest[field] != os.environ[key].lower() or not re.fullmatch(r"[0-9a-f]{64}", manifest[field]):
            raise ValueError("manifest/archive pin mismatch"):
    
    if not set(REQUIRED).issubset(manifest["image_sha256"]):
        raise ValueError("Missing required image hashes")
    
    verify_stage(path, manifest)

    print("STAGED IMAGE VALIDATION PASSED")

if __name__ == "__main__":
    try:
        action = sys.argv[1]

        if action == "validate":
            print(json.dumps(validation()[0], indent=2))
        
        elif action == "stage":
            stage()
        
        elif action == "verify":
            verify_existing()
        
        else:
            raise ValueError("Unknown action")
    
    except (OSError, ValueError, KeyError, tarfile.TarError, zipfile.BadZipFile, subprocess.CallProcessError) as exc:
        sys.exit(f"Artifact validation failed: {exc}")