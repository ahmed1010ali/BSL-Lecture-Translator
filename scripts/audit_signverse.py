"""Measure public metadata only. Video IDs, subtitles, shards and verified assets differ."""

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    evidence = ROOT / "datasets/motion-audit/evidence"
    api = json.loads((evidence / "signverse-api.json").read_text())
    tree = json.loads((evidence / "signverse-tree.json").read_text())
    with (evidence / "signverse-split.csv").open(encoding="utf-8-sig", newline="") as stream:
        split = list(csv.DictReader(stream))
    with (evidence / "signverse-processed.csv").open(encoding="utf-8-sig", newline="") as stream:
        processed = list(csv.DictReader(stream))
    bfi = [row for row in split if row["sign_language"] == "bfi"]
    ids = {row["video_id"] for row in bfi}
    runtime = [row for row in processed if row["video_id"] in ids]
    progress = json.loads((evidence / "signverse-upload-progress.json").read_text())
    mapping = {
        name: sorted(ids & set(value.get("folders", [])))
        for name, value in progress["archives"].items()
    }
    mapping = {name: found for name, found in mapping.items() if found}
    sizes = {
        row["path"].split("/")[-1]: row["size"]
        for row in tree
        if row["type"] == "file" and row["path"].endswith(".tar")
    }
    fields = [
        "duration_sec",
        "subtitle_en",
        "subtitle_en_source",
        "subtitle_texts_json",
        "archive_name",
        "process_status",
        "upload_status",
    ]
    audit = {
        "audit_date": "2026-12-06",
        "revision": api["sha"],
        "metadata_rows": len(split),
        "metadata_unique_video_ids": len({x["video_id"] for x in split}),
        "bfi_video_rows": len(bfi),
        "bfi_unique_video_ids": len(ids),
        "bfi_splits": dict(Counter(row["split"] for row in bfi)),
        "bfi_subtitle_segment_count": None,
        "bfi_runtime_rows": len(runtime),
        "bfi_runtime_nonempty_fields": {
            key: sum(bool(row[key]) for row in runtime) for key in fields
        },
        "bfi_archive_manifest_video_ids": len({v for values in mapping.values() for v in values}),
        "bfi_uploaded_folder_ids": len(ids & set(progress["uploaded_folders"])),
        "bfi_containing_shards": len(mapping),
        "bfi_containing_shards_found_in_tree": sum(name in sizes for name in mapping),
        "bfi_containing_shard_bytes_including_other_languages": sum(
            sizes[name] for name in mapping if name in sizes
        ),
        "tree_tar_count": len(sizes),
        "tree_tar_bytes": sum(sizes.values()),
        "tree_all_current_file_bytes": sum(x.get("size", 0) for x in tree if x["type"] == "file"),
        "api_used_storage_bytes": api["usedStorage"],
        "gated": api["gated"],
        "unique_bfi_archive_paths": sorted(mapping),
        "missing_mapped_archive_paths": sorted(set(progress["archives"]) - set(sizes)),
        "bfi_motion_files_downloaded": 0,
        "verified_bfi_motion_samples": 0,
        "exact_bfi_durations": None,
        "exact_bfi_motion_bytes": None,
        "note": "Manifest membership is unverified; no tar/NPZ/caption payload downloaded.",
    }
    (ROOT / "provenance/signverse-audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    delivery = {
        "audit_date": "2026-12-06",
        "revision": api["sha"],
        "bfi_mapping_shard_size_disagreements": sum(
            progress["archives"][name].get("size_bytes") != sizes.get(name) for name in mapping
        ),
        "all_mapping_shard_size_disagreements": sum(
            row.get("size_bytes") != sizes[name]
            for name, row in progress["archives"].items()
            if name in sizes
        ),
        "bfi_ids_without_archive_mapping": len(
            ids - {v for group in mapping.values() for v in group}
        ),
        "note": (
            "Names/sizes do not prove shard contents. Reconcile mapping before selective retrieval."
        ),
    }
    (ROOT / "provenance/signverse-delivery-audit.json").write_text(
        json.dumps(delivery, indent=2) + "\n", encoding="utf-8"
    )
    metadata = []
    for row in bfi:
        archives = [name for name, values in mapping.items() if row["video_id"] in values]
        metadata.append(
            {
                **row,
                "candidate_archives": archives,
                "duration_seconds": None,
                "subtitle_segments": None,
                "tracking_identity": None,
            }
        )
    out = ROOT / "datasets/catalogue/signverse"
    out.mkdir(parents=True, exist_ok=True)
    (out / "bfi-metadata.json").write_text(
        json.dumps(
            {
                "provider": "signverse",
                "signed_language": "bfi",
                "revision": api["sha"],
                "slug": "signverse-bfi-audit",
                "name": "SignVerse BSL metadata audit",
                "source_url": "https://huggingface.co/datasets/SignerX/SignVerse-2M",
                "provenance": {"revision": api["sha"], "metadata_only": True},
                "records": metadata,
                "audit": audit,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({k: v for k, v in audit.items() if not k.endswith("paths")}, indent=2))


if __name__ == "__main__":
    main()
