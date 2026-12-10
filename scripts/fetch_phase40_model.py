"""Explicit pinned checkpoint transfer in bounded resumable ranges, with final SHA verification."""

import hashlib
import json
import time
import urllib.request
from pathlib import Path


def download(url, path, size, sha256, *, block=4 * 1024 * 1024, attempts=5):
    path = Path(path)
    part = path.with_suffix(".part")
    if path.exists():
        if hashlib.file_digest(path.open("rb"), "sha256").hexdigest() != sha256:
            raise ValueError("Existing checkpoint checksum mismatch")
        return
    if part.exists() and part.stat().st_size > size:
        raise ValueError("Oversized partial checkpoint")
    while (offset := part.stat().st_size if part.exists() else 0) < size:
        end = min(size - 1, offset + block - 1)
        for retry in range(attempts):
            try:
                request = urllib.request.Request(url, headers={"Range": f"bytes={offset}-{end}"})
                with urllib.request.urlopen(request, timeout=45) as response:
                    expected = f"bytes {offset}-{end}/{size}"
                    if response.status != 206 or response.headers.get("Content-Range") != expected:
                        raise ValueError("Server did not honour the exact bounded range")
                    data = response.read(end - offset + 2)
                if len(data) != end - offset + 1:
                    raise OSError("Incomplete range")
                with part.open("ab") as output:
                    output.write(data)
                print(f"checkpoint {end + 1}/{size}", flush=True)
                break
            except OSError:
                if retry == attempts - 1:
                    raise
                time.sleep(min(2**retry, 8))
    if hashlib.file_digest(part.open("rb"), "sha256").hexdigest() != sha256:
        raise ValueError(
            "Complete checkpoint checksum mismatch; partial file retained for inspection"
        )
    part.replace(path)


def main():
    manifest = json.loads(Path("provenance/phase40-models.json").read_text())
    item = manifest["models"]["qwen"]
    if item["licence"] != "apache-2.0":
        raise ValueError("Checkpoint-specific licence audit required")
    root = Path("datasets/translation-models/phase40")
    root.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/{item['repo']}/resolve/{item['revision']}/{item['file']}"
    download(url, root / item["file"], item["bytes"], item["sha256"])
    card = urllib.request.urlopen(
        f"https://huggingface.co/{item['repo']}/raw/{item['revision']}/README.md", timeout=30
    ).read(128 * 1024)
    (root / "qwen-model-card.md").write_bytes(card)
    item["evidence_sha256"] = hashlib.sha256(card).hexdigest()
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
