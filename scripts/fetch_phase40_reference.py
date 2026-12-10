"""Fetch only the two audited public text-evidence pages; never import media or create grants."""

import hashlib
import json
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

SOURCE = "https://www.research.ed.ac.uk/en/publications/bsl-signers-combine-different-semiotic-strategies-to-negate-claus/"
LICENCE = "https://creativecommons.org/licenses/by/4.0/"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "BSL-Research-Evidence/0.4"})
    with urllib.request.urlopen(request, timeout=30) as response:
        resolved = response.geturl()
        if urllib.parse.urlsplit(resolved).hostname != urllib.parse.urlsplit(url).hostname:
            raise ValueError("Evidence redirected outside its audited publisher host")
        data = response.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("Evidence exceeds the bounded HTML budget")
    return data, resolved


def acquire(root):
    root = Path(root)
    if root.exists():
        raise ValueError("Preserve existing evidence; choose a new empty destination")
    source, source_url = fetch(SOURCE)
    licence, licence_url = fetch(LICENCE)
    if b"creativecommons.org/licenses/by/4.0" not in source or b"opli-2025-0063" not in source:
        raise ValueError("Current exact article/CC BY 4.0 evidence not established; audit required")
    if b"creativecommons.org/licenses/by/4.0" not in licence:
        raise ValueError("Unexpected licence deed content; audit required")
    manifest = {}
    date = datetime.now(UTC).date().isoformat()
    root.mkdir(parents=True)
    for name, data, requested, resolved in (
        ("source", source, SOURCE, source_url),
        ("licence", licence, LICENCE, licence_url),
    ):
        (root / f"{name}.html").write_bytes(data)
        manifest[name] = {
            "url": requested,
            "resolved_url": resolved,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "date": date,
        }
    (root / "evidence.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destination", type=Path, default=Path("datasets/translation-linguistics/phase40-current")
    )
    options = parser.parse_args()
    result = acquire(options.destination)
    print(
        json.dumps(
            {
                "evidence": str(options.destination),
                "pages": len(result),
                "media_downloaded": False,
                "permissions_imported": False,
            }
        )
    )
