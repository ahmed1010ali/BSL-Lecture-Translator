"""Recompute technical experiment metrics from retained outputs; never infer BSL accuracy."""

import argparse
import collections
import csv
import json
import math
import statistics
from pathlib import Path


def summarise(records):
    if not records:
        raise ValueError("No actual experiment records")
    fingerprints = {row["experiment_fingerprint"] for row in records}
    pairs = {(row["input_id"], row["mode"]) for row in records}
    if len(fingerprints) != 1 or len(pairs) != len(records):
        raise ValueError("Mixed experiments or duplicate input/condition pairs")
    sources = {}
    for row in records:
        if row["mode"] not in "ABCD" or len(row["mode"]) != 1:
            raise ValueError("Unknown condition")
        key = row["input_id"]
        source = row["document"]["source"]
        if key in sources and sources[key] != source:
            raise ValueError("Conditions must use identical source and context")
        sources[key] = source
        if row["linguistic_accuracy"] is not None or row["reference_bsl"] is not None:
            raise ValueError("This experiment has no authoritative linguistic references")
        if not math.isfinite(row["wall_seconds"]) or row["wall_seconds"] < 0:
            raise ValueError("Invalid measured elapsed time")
    modes = {}
    for mode in "ABCD":
        rows = [row for row in records if row["mode"] == mode]
        if not rows:
            continue
        elapsed = sorted(row["wall_seconds"] for row in rows)
        valid = [row for row in rows if row["model_schema_valid"] is True]
        failed = [row for row in rows if row["model_schema_valid"] is not True]
        reasons = collections.Counter()
        for row in failed:
            performance = row["document"]["provenance"].get("performance")
            reasons[
                performance.get("finish_reason", "unknown") if performance else "no_result"
            ] += 1
        modes[mode] = {
            "runs": len(rows),
            "valid_model_outputs": len(valid),
            "failed_or_blocked": len(failed),
            "failed_finish_reasons": dict(reasons),
            "mean_wall_seconds": statistics.mean(elapsed),
            "median_wall_seconds": statistics.median(elapsed),
            "p95_wall_seconds": elapsed[math.ceil(0.95 * len(elapsed)) - 1],
            "total_wall_seconds": sum(elapsed),
            "valid_outputs_with_nonempty_gloss": sum(
                bool(row["document"]["proposal"]["provisional_gloss_sequence"]) for row in valid
            ),
            "valid_outputs_with_selected_signs": sum(
                bool(row["document"]["proposal"]["candidate_sign_ids"]) for row in valid
            ),
            "runs_with_licensed_text_retrieved": sum(
                bool(row["document"]["knowledge_sources"]) for row in rows
            ),
            "mean_flagged_terms": statistics.mean(
                len(row["document"]["unsupported_terminology"]) for row in rows
            ),
            "approved_examples_retrieved": sum(
                row["document"]["provenance"]["approved_example_count"] for row in rows
            ),
            "linguistic_accuracy": None,
        }
    return {
        "fingerprint": next(iter(fingerprints)),
        "records": len(records),
        "distinct_English_inputs": len(sources),
        "complete_100_by_four": len(sources) == 100 and len(records) == 400,
        "modes": modes,
        "authoritative_bsl_references": 0,
        "qualified_human_reviews": 0,
        "training_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("artifacts/translation/phase40"))
    parser.add_argument("--allow-partial", action="store_true")
    options = parser.parse_args()
    records = [
        json.loads(line)
        for line in (options.root / "experiments.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    result = summarise(records)
    if not result["complete_100_by_four"] and not options.allow_partial:
        raise ValueError(
            "Experiment incomplete; preserve it and resume, or explicitly request a partial report"
        )
    (options.root / "evaluation-metrics.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    with (options.root / "experiment-summary.csv").open(
        "w", newline="", encoding="utf-8"
    ) as output:
        writer = csv.writer(output)
        writer.writerow(
            [
                "label",
                "input_id",
                "mode",
                "model_schema_valid",
                "wall_seconds",
                "flagged_terms",
                "provider_error",
                "gloss_proposals",
                "candidate_sign_ids",
            ]
        )
        for row in records:
            doc = row["document"]
            writer.writerow(
                [
                    doc["label"],
                    row["input_id"],
                    row["mode"],
                    row["model_schema_valid"],
                    row["wall_seconds"],
                    len(doc["unsupported_terminology"]),
                    doc["provider_error"],
                    json.dumps(doc["proposal"]["provisional_gloss_sequence"]),
                    json.dumps(doc["proposal"]["candidate_sign_ids"]),
                ]
            )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
