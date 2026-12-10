"""Official CC0 MakeHuman assets and isolated Blender/MPFB toolchain, with receipts."""

import hashlib
import json
import re
import shutil
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path("datasets/avatar-audit/phase31")


def fetch(url, name, limit):
    path = ROOT / name
    if path.exists():
        return path
    part = path.with_suffix(path.suffix + ".part")
    for attempt in range(96):
        offset = part.stat().st_size if part.exists() else 0
        request = urllib.request.Request(
            url, headers={"Range": f"bytes={offset}-{offset + 8 * 1024 * 1024 - 1}"}
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                total = int(response.headers.get("Content-Length", 0)) + offset
                if response.status == 206:
                    match = re.fullmatch(
                        r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("Content-Range", "")
                    )
                    if not match or int(match[1]) != offset:
                        raise ValueError("Invalid resume response")
                    total = int(match[3])
                else:
                    offset = 0
                    total = int(response.headers.get("Content-Length", 0))
                if total > limit:
                    raise ValueError("Official download exceeded the audited bound")
                with part.open("ab" if offset else "wb") as handle:
                    for chunk in iter(lambda: response.read(256 * 1024), b""):
                        offset += len(chunk)
                        if offset > limit:
                            raise ValueError("Oversized official archive")
                        handle.write(chunk)
                if not total or offset == total:
                    part.replace(path)
                    return path
                time.sleep(0.5)
        except (TimeoutError, urllib.error.URLError, ConnectionError):
            print(
                json.dumps(
                    {
                        "retry": name,
                        "attempt": attempt + 1,
                        "retained_bytes": part.stat().st_size if part.exists() else 0,
                    }
                ),
                flush=True,
            )
            time.sleep(1)
    raise RuntimeError("Bounded official download retries exhausted")


def safe_unpack(path, destination):
    destination.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as bundle:
            if sum(n.file_size for n in bundle.infolist()) > 2 * 1024**3:
                raise ValueError("Oversized archive")
            for member in bundle.infolist():
                target = (destination / member.filename).resolve()
                if not target.is_relative_to(destination.resolve()):
                    raise ValueError("Unsafe archive path")
                if (member.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Archive symlink blocked")
            bundle.extractall(destination)
    else:
        with tarfile.open(path) as bundle:
            bundle.extractall(destination, filter="data")


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    records = []
    pinned = json.loads(Path("provenance/avatar-phase31-sources.json").read_text())
    tag, commit = pinned["mpfb_tag"], pinned["mpfb_commit"]
    sources = [
        (
            d["url"],
            d["file"],
            d["bytes"] + 1024,
            "mpfb"
            if d["file"] == "mpfb.zip"
            else "system-assets"
            if d["file"] == "system-assets-cc0.zip"
            else None,
        )
        for d in pinned["downloads"]
    ]
    for url, name, limit, extract in sources:
        path = fetch(url, name, limit)
        with path.open("rb") as handle:
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()
        expected_archive = next(d["sha256"] for d in pinned["downloads"] if d["file"] == name)
        if checksum != expected_archive:
            raise ValueError(f"Pinned archive checksum mismatch: {name}")
        if name.startswith("blender-"):
            sums = fetch(
                "https://download.blender.org/release/Blender4.5/blender-4.5.3.sha256",
                "blender-4.5.3.sha256",
                100000,
            ).read_text()
            expected = next(line.split()[0] for line in sums.splitlines() if name in line)
            if checksum != expected:
                raise ValueError("Blender vendor checksum mismatch")
        if extract:
            safe_unpack(path, ROOT / extract)
        if name.endswith(".tar.xz"):
            staging = ROOT / "blender-dist" / name
            staging.parent.mkdir(exist_ok=True)
            if not staging.exists() or hashlib.sha256(staging.read_bytes()).hexdigest() != checksum:
                shutil.copyfile(path, staging)
        records.append({"url": url, "file": name, "bytes": path.stat().st_size, "sha256": checksum})
        print(json.dumps(records[-1]), flush=True)
        (ROOT / "download-receipt.json").write_text(
            json.dumps(
                {
                    "mpfb_tag": tag,
                    "mpfb_commit": commit,
                    "asset_licence_evidence": "https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html",
                    "downloads": records,
                },
                indent=2,
            ),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
