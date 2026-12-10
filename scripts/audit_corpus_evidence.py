"""Recompute the bounded catalogue audit from retained source metadata, with no network."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    root = ROOT / "datasets/bslcorpus/evidence"
    lexical = json.loads((root / "primo-lexical20.json").read_text())
    narrative = json.loads((root / "primo-narrative-one.json").read_text())
    manifest = json.loads((ROOT / "datasets/catalogue/bslcorpus/manifest.json").read_text())
    docs = lexical["docs"] + narrative["docs"]
    audit = {
        "audit_date": "2026-12-06",
        "scope": "Bounded public metadata sample; no media bodies",
        "lexical_collection_reported_total": lexical["info"]["total"],
        "lexical_metadata_records_inspected": len(lexical["docs"]),
        "narrative_metadata_records_inspected": len(narrative["docs"]),
        "sampled_delivery_not_available": sum(
            x["delivery"].get("displayedAvailability") == "Not available" for x in docs
        ),
        "sampled_delivery_links": sum(len(x["delivery"].get("link") or []) for x in docs),
        "legacy_licence_records": [
            {
                "title": x["pnx"]["display"]["title"],
                "record_id": x["pnx"]["control"]["recordid"],
                "rights": x["pnx"]["display"].get("rights", []),
            }
            for x in docs
            if any("NonCommercial" in value for value in x["pnx"]["display"].get("rights", []))
        ],
        "lexical_eaf_query_hits": json.loads((root / "primo-lexical-eaf.json").read_text())["info"][
            "total"
        ],
        "BF6n_eaf_query_hits": json.loads((root / "primo-narrative-eaf.json").read_text())["info"][
            "total"
        ],
        "visible_lexical_sessions": manifest["provenance"]["sources"][0]["visible_sessions"],
        "visible_narrative_sessions": manifest["provenance"]["sources"][1]["visible_sessions"],
        "import_manifest_sessions": len(manifest["records"]),
        "lexical_prompt_list_count": manifest["provenance"]["published_word_list_count"],
        "candidate_lexical_prompts": manifest["candidate_lexical_prompts"],
        "candidate_narrative_sessions": [
            x["id"] for x in manifest["records"] if x["activity"] == "narrative"
        ],
        "media_downloaded": 0,
        "human_media_verified": 0,
        "eaf_files_downloaded": 0,
        "durations": None,
        "video_formats": None,
        "isolated_sign_timestamps": None,
        "broken_media_links": None,
    }
    (ROOT / "provenance/bslcorpus-audit.json").write_text(
        json.dumps(audit, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
