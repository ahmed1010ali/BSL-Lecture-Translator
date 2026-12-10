"""Explicit bounded provisioning of audited model bundles, never called at runtime."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path


def main(
    manifest_path="provenance/phase32-models.json", target_path="datasets/capture-models/phase32"
):
    manifest = json.loads(Path(manifest_path).read_text())
    target = Path(target_path)
    target.mkdir(parents=True, exist_ok=True)
    for key, item in manifest["models"].items():
        if item["licence"] != "apache-2.0":
            raise ValueError("Model-specific licence review required")
        path = target / item["file"]
        if not path.exists():
            url = f"https://huggingface.co/{item['repo']}/resolve/{item['revision']}/{item['file']}"
            part = path.with_suffix(".part")
            with urllib.request.urlopen(url, timeout=60) as response, part.open("wb") as output:
                count = 0
                for chunk in iter(lambda: response.read(256 * 1024), b""):
                    count += len(chunk)
                    if count > item["bytes"]:
                        raise ValueError("Model size exceeds audited bound")
                    output.write(chunk)
            if (
                part.stat().st_size != item["bytes"]
                or hashlib.sha256(part.read_bytes()).hexdigest() != item["sha256"]
            ):
                raise ValueError("Model checksum mismatch")
            part.replace(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError("Existing model checksum mismatch")
        evidence = target / f"{key}-model-card.md"
        url = f"https://huggingface.co/{item['repo']}/raw/{item['revision']}/README.md"
        evidence.write_bytes(urllib.request.urlopen(url, timeout=30).read(128 * 1024))
        item["evidence_sha256"] = hashlib.sha256(evidence.read_bytes()).hexdigest()
        print(key, item["bytes"], item["sha256"], flush=True)
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="provenance/phase32-models.json")
    parser.add_argument("--target", default="datasets/capture-models/phase32")
    args = parser.parse_args()
    main(args.manifest, args.target)
