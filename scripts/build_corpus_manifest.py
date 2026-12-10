"""Reproduce measured discovery from saved public pages; never requests video streams."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
# HTML parsing module also defines ORM seed helpers, so use configured Django.
import os  # noqa: E402

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings_test")
import django  # noqa: E402

django.setup()
from catalogue.bslcorpus import discover_open_index  # noqa: E402
from catalogue.http import file_sha256  # noqa: E402


def main():
    evidence = ROOT / "datasets/bslcorpus/evidence"
    manifest = {
        "provider": "bslcorpus",
        "slug": "bslcorpus-open-audit",
        "name": "BSL Corpus open index audit",
        "version": "2026-12-06-belfast-16-40",
        "signed_language": "bfi",
        "source_url": "https://bslcorpusproject.org/cava/open-access-data/",
        "provenance": {
            "scope": "Two public Belfast 16–40 index pages only; not a whole corpus census.",
            "sources": [],
        },
        "records": [],
        "candidate_lexical_prompts": [],
    }
    for name, activity, path in [
        ("lexical-young", "lexical", "lexical-elicitation-task"),
        ("narrative-young", "narrative", "narratives"),
    ]:
        url = f"https://bslcorpusproject.org/data/region/belfast/{path}/16-40/"
        page = evidence / (name + ".html")
        result = discover_open_index(page.read_text(encoding="utf-8"), url, activity)
        manifest["provenance"]["sources"].append(
            {"url": url, "sha256": file_sha256(page), "visible_sessions": len(result["records"])}
        )
        manifest["records"].extend(
            result["records"] if activity == "lexical" else result["records"][:3]
        )
        if activity == "lexical":
            manifest["candidate_lexical_prompts"] = result["prompts"][:20]
            manifest["provenance"]["published_word_list_count"] = len(result["prompts"])
    manifest["provenance"]["open_terms_sha256"] = file_sha256(evidence / "page-0.html")
    folder = ROOT / "datasets/catalogue/bslcorpus"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
