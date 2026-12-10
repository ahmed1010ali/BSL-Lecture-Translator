"""Bounded public documentation/metadata audit. Never retrieves videos or restricted files."""

import json
import sys
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from catalogue.http import PublicClient, file_sha256  # noqa: E402

PAGES = {
    "page-0.html": "https://bslcorpusproject.org/cava/open-access-data/",
    "page-1.html": "https://bslcorpusproject.org/cava/acknowledgements-and-citation/",
    "page-2.html": "https://bslcorpusproject.org/cava/",
    "lexical-young.html": (
        "https://bslcorpusproject.org/data/region/belfast/lexical-elicitation-task/16-40/"
    ),
    "narrative-young.html": "https://bslcorpusproject.org/data/region/belfast/narratives/16-40/",
}
QUERIES = {
    "primo-lexical20.json": ("cdparentid,exact,81354490160004761", 20),
    "primo-lexical-eaf.json": ("cdparentid,exact,81354490160004761,AND;any,contains,eaf", 3),
    "primo-narrative-one.json": ("title,exact,BF1n", 3),
    "primo-narrative-eaf.json": ("title,contains,BF6n.eaf", 3),
}


def main():
    root = ROOT / "datasets/bslcorpus/evidence"
    root.mkdir(parents=True, exist_ok=True)
    client = PublicClient(
        {"bslcorpusproject.org", "ucl.primo.exlibrisgroup.com"},
        state_path=root / "http-cooldowns.json",
    )
    urls = dict(PAGES)
    for name, (query, limit) in QUERIES.items():
        urls[name] = "https://ucl.primo.exlibrisgroup.com/primaws/rest/pub/pnxs?" + urlencode(
            {
                "vid": "44UCL_INST:UCL_VU2",
                "q": query,
                "scope": "browse_search",
                "offset": 0,
                "limit": limit,
                "lang": "en",
                "isCDSearch": "true",
            }
        )
    receipts = []
    for name, url in urls.items():
        path = root / name
        if not path.exists():
            with client.open(url) as response:
                content = response.read(5 * 1024 * 1024 + 1)
                if len(content) > 5 * 1024 * 1024:
                    raise ValueError("Documentation/metadata response exceeds 5 MiB")
                if name.endswith(".json"):
                    json.loads(content)
                path.write_bytes(content)
        receipts.append(
            {"file": name, "url": url, "sha256": file_sha256(path), "bytes": path.stat().st_size}
        )
    (root / "receipts.json").write_text(json.dumps(receipts, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    main()
