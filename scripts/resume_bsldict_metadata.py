"""Validate the existing transfer prefix and resume the publisher's explicit metadata file."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from catalogue.http import METADATA_URL, PublishedMetadataClient, download  # noqa: E402


def main():
    target = ROOT / "datasets/bsldict/source/bsldict_v1.pkl"
    client = PublishedMetadataClient(state_path=target.parent / "http-cooldowns.json")
    with client.open(METADATA_URL, method="HEAD") as response:
        expected_size = int(response.headers["Content-Length"])
        etag = response.headers.get("ETag")
        modified = response.headers.get("Last-Modified")
    if target.exists() and target.stat().st_size < expected_size:
        with client.open(METADATA_URL, headers={"Range": "bytes=0-31"}) as response:
            if response.status != 206 or response.headers.get("ETag") != etag:
                raise ValueError("Cannot establish transfer continuity")
            prefix = response.read(32)
        with target.open("rb") as local:
            if local.read(32) != prefix:
                raise ValueError("Existing prefix differs from the published file")
        target.replace(target.with_name(target.name + ".part"))
        target.with_name(target.name + ".part.json").write_text(
            json.dumps(
                {
                    "url": METADATA_URL,
                    "etag": etag,
                    "last_modified": modified,
                    "total": expected_size,
                }
            )
        )
    receipt = download(
        client,
        METADATA_URL,
        target,
        max_bytes=250 * 1024 * 1024,
        expected_sha256="3e07487a7d64c2ece8a1cfffdc2ff54dd879bb6db2bb79e4e5e00bb9e9b415dc",
    )
    (target.parent / "receipt.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps(receipt), flush=True)


if __name__ == "__main__":
    main()
