"""Write reviewable provenance/permission deliverables from the actual private DB export."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads(
        (ROOT / "artifacts/phase21-registry-export.json").read_text(encoding="utf-8-sig")
    )
    provenance = {
        "audit_date": "2026-12-06",
        "scope": "Phase 2.2 public metadata/motion investigation",
        "human_videos_downloaded": 0,
        "participant_rights_cleared": False,
        "translation_available": False,
        "datasets": data["datasets"],
        "corpus_document_receipts": json.loads(
            (ROOT / "datasets/bslcorpus/evidence/receipts.json").read_text()
        ),
        "corpus_bounded_measurements": json.loads(
            (ROOT / "provenance/bslcorpus-audit.json").read_text()
        ),
    }
    motion = ROOT / "provenance/signverse-audit.json"
    if motion.exists():
        provenance["signverse_bounded_measurements"] = json.loads(motion.read_text())
        provenance["signverse_delivery_conflicts"] = json.loads(
            (ROOT / "provenance/signverse-delivery-audit.json").read_text()
        )
        provenance["motion_document_receipts"] = json.loads(
            (ROOT / "datasets/motion-audit/evidence/receipts.json").read_text()
        )
    (ROOT / "DATASET_PROVENANCE.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (ROOT / "PERMISSION_MATRIX.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data["permissions"][0]))
        writer.writeheader()
        writer.writerows(data["permissions"])
    print(
        f"Wrote {len(data['datasets'])} datasets and "
        f"{len(data['permissions'])} permission decisions"
    )


if __name__ == "__main__":
    main()
