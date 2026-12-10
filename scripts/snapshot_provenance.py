"""Snapshot inspected reference sources and installed dependency metadata; no downloads."""

import hashlib
import importlib.metadata
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "provenance"
REFERENCES = {
    "genai-asl-avatar-generator": [
        "README.md",
        "LICENSE",
        "dataprep/requirements.txt",
        "dataprep/env_setup.cmd",
        "dataprep/create_pose_videos.py",
        "backend/functions/gloss2pose/app.py",
    ],
    "bsldict": [
        "README.md",
        "environment.yml",
        "bsldict/README.md",
        "models/download_models.sh",
        "demo/demo.py",
    ],
    "spoken-to-signed-translation": [
        "README.md",
        "LICENSE",
        "pyproject.toml",
        "spoken_to_signed/text_to_gloss/nmt.py",
        "spoken_to_signed/pose_to_video/__init__.py",
    ],
    "guidance-for-american-sign-language-3d-avatar-translator-on-aws": [
        "README.md",
        "LICENSE",
        "source/layers/langchain-common-deps/requirements.txt",
        "source/functions/TranslationTrigger/TranslationTrigger.py",
        "source/ue/Source/ASLMetaHuman/Private/Core/ASLAlgorithms.cpp",
        "source/ue/Source/ASLMetaHuman/Private/Utilities/UnrealAPI.cpp",
    ],
    "Kozha": [
        "README.md",
        "LICENSE",
        "server/requirements.txt",
        "server/server.py",
        "backend/chat2hamnosys/README.md",
        "backend/chat2hamnosys/requirements.txt",
    ],
}


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def main():
    OUT.mkdir(exist_ok=True)
    records = []
    for name, files in REFERENCES.items():
        path = ROOT / "references" / name
        records.append(
            {
                "repository": name,
                "commit": git(path, "rev-parse", "HEAD"),
                "origin": git(path, "remote", "get-url", "origin"),
                "working_tree_status": git(path, "status", "--short"),
                "source_sha256": {
                    name: hashlib.sha256((path / name).read_bytes()).hexdigest() for name in files
                },
            }
        )
    (OUT / "reference-inventory.json").write_text(
        json.dumps({"audit_date": "2026-12-05", "repositories": records}, indent=2) + "\n",
        encoding="utf-8",
    )
    packages = []
    for dist in importlib.metadata.distributions():
        packages.append(
            {
                "name": dist.metadata["Name"],
                "version": dist.version,
                "license_expression": dist.metadata.get("License-Expression"),
                "license_metadata": dist.metadata.get("License"),
            }
        )
    (OUT / "python-dependencies.json").write_text(
        json.dumps(sorted(packages, key=lambda p: p["name"].lower()), indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Recorded {len(records)} reference revisions and {len(packages)} installed packages.")


if __name__ == "__main__":
    main()
