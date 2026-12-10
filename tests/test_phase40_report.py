"""Technical aggregates must preserve failures and paired source identity."""

import copy
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "phase40_report", Path(__file__).parents[1] / "scripts/report_phase40.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def records():
    return [
        {
            "experiment_fingerprint": "unit",
            "input_id": "unit-1",
            "mode": mode,
            "wall_seconds": 1.5,
            "model_schema_valid": mode != "B",
            "linguistic_accuracy": None,
            "reference_bsl": None,
            "document": {
                "source": {"source_english": "Original unit English"},
                "proposal": {"provisional_gloss_sequence": [], "candidate_sign_ids": []},
                "knowledge_sources": [],
                "unsupported_terminology": [],
                "provenance": {
                    "performance": {"finish_reason": "length" if mode == "B" else "stop"},
                    "approved_example_count": 0,
                },
            },
        }
        for mode in "ABCD"
    ]


def test_metrics_distinguish_failed_models_from_valid_empty_research_records():
    result = module.summarise(records())
    assert result["records"] == 4 and not result["complete_100_by_four"]
    assert result["modes"]["A"]["valid_model_outputs"] == 1
    assert result["modes"]["A"]["valid_outputs_with_nonempty_gloss"] == 0
    assert result["modes"]["B"]["failed_finish_reasons"] == {"length": 1}
    assert result["modes"]["A"]["linguistic_accuracy"] is None


def test_mixed_source_context_or_duplicate_pairs_cannot_be_compared():
    rows = records()
    rows[1]["document"]["source"]["source_english"] = "Different unit English"
    with pytest.raises(ValueError, match="identical source"):
        module.summarise(rows)
    rows = records()
    rows.append(copy.deepcopy(rows[0]))
    with pytest.raises(ValueError, match="duplicate"):
        module.summarise(rows)
