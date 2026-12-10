"""Fetch only the explicitly published metadata and small authoritative source documents.

No original video or weights are requested. The metadata remains an inert pickle here.
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from catalogue.http import METADATA_URL, PublishedMetadataClient, download  # noqa: E402

BASE = "https://www.robots.ox.ac.uk/~vgg/research/bsldict/"


def main():
    target = ROOT / "datasets" / "bsldict" / "source"
    target.mkdir(parents=True, exist_ok=True)
    for name, url in {
        "official.html": BASE,
        "license.txt": BASE + "license.txt",
    }.items():
        path = target / name
        if not path.exists():
            request = urllib.request.Request(
                url, headers={"User-Agent": "BSLLectureTranslator-Audit/0.2"}
            )
            with (
                urllib.request.urlopen(request, timeout=60) as response,
                path.with_suffix(path.suffix + ".part").open("wb") as output,
            ):
                body = response.read(256 * 1024 + 1)
                if len(body) > 256 * 1024:
                    raise ValueError("Source documentation exceeds its size limit")
                output.write(body)
            path.with_suffix(path.suffix + ".part").replace(path)
        digest = hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
        print(
            json.dumps(
                {
                    "file": str(path.relative_to(ROOT)),
                    "bytes": path.stat().st_size,
                    "sha256": digest,
                    "source": url,
                }
            ),
            flush=True,
        )
    receipt = download(
        PublishedMetadataClient(state_path=target / "http-cooldowns.json"),
        METADATA_URL,
        target / "bsldict_v1.pkl",
        max_bytes=250 * 1024 * 1024,
        expected_sha256="3e07487a7d64c2ece8a1cfffdc2ff54dd879bb6db2bb79e4e5e00bb9e9b415dc",
    )
    (target / "receipt.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
