import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_initial_registry_covers_all_required_categories_and_blocks_assets():
    records = json.loads((ROOT / "provenance/registry.json").read_text())["records"]
    assert {record["category"] for record in records} == {
        "source_code",
        "dataset",
        "original_video",
        "model_weights",
        "motion_data",
        "avatar_asset",
        "font_render_asset",
        "dependency",
    }
    ids = {record["id"] for record in records}
    assert len(ids) == len(records)
    for record in records:
        assert record["production_render_allowed"] is False
        if record.get("licence_scope") == "metadata":
            assert record["category"] == "dataset"
            assert record["license"].startswith(("CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-NC-4.0"))
            assert record["decision"] in {"permitted", "allowed"}
        else:
            assert record["decision"] != "permitted"
        assert set(record["parents"]) <= ids
        assert record["license"] and record["evidence"]


def test_reference_inventory_has_five_pinned_clean_repositories():
    records = json.loads((ROOT / "provenance/reference-inventory.json").read_text())["repositories"]
    assert len(records) == 5
    for record in records:
        assert len(record["commit"]) == 40
        assert record["working_tree_status"] == ""
        assert record["source_sha256"]
        assert all(len(value) == 64 for value in record["source_sha256"].values())
