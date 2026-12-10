"""Resumable A/B/C/D local experiments on the identical original English inputs."""

import hashlib
import json
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from studio.translation.data import evaluation_set
from studio.translation.engine import generate
from studio.translation.schema import PROMPT_VERSION, validate_document


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--model", default="qwen2.5-0.5b-phase40")
        parser.add_argument("--provider", choices=("llama_cpp", "ollama"), default="llama_cpp")
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        if not 1 <= options["limit"] <= 100:
            raise ValueError("Bounded original evaluation set required")
        actor, created = get_user_model().objects.get_or_create(
            username="phase40-evaluation-fixture", defaults={"is_active": False}
        )
        if created:
            actor.set_unusable_password()
            actor.save()
        root = settings.TRANSLATION_ROOT / "phase40"
        root.mkdir(parents=True, exist_ok=True)
        path = root / "experiments.jsonl"
        inputs = evaluation_set()[: options["limit"]]
        fingerprint = hashlib.sha256(
            json.dumps(
                {
                    "inputs": evaluation_set(),
                    "model": options["model"],
                    "provider": options["provider"],
                    "prompt": PROMPT_VERSION,
                    "checkpoint": settings.TRANSLATION_MODEL_SHA256,
                },
                sort_keys=True,
            ).encode()
        ).hexdigest()
        done = set()
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                record = json.loads(line)
                if record["experiment_fingerprint"] != fingerprint:
                    raise ValueError(
                        "Existing experiment has another source/model/prompt; "
                        "preserve it before a new run"
                    )
                done.add((record["input_id"], record["mode"]))
        for item in inputs:
            for mode in ("A", "B", "C", "D"):
                if (item["id"], mode) in done:
                    continue
                source = {
                    k: item[k]
                    for k in (
                        "source_english",
                        "start_ms",
                        "end_ms",
                        "speaker",
                        "previous_context",
                        "following_context",
                    )
                }
                source["segment_id"] = item["id"]
                start = time.perf_counter()
                doc = generate(
                    source, actor, provider=options["provider"], model=options["model"], mode=mode
                )
                validate_document(doc)
                record = {
                    "experiment_fingerprint": fingerprint,
                    "input_id": item["id"],
                    "mode": mode,
                    "document": doc,
                    "wall_seconds": time.perf_counter() - start,
                    "model_schema_valid": doc["model_output_valid"],
                    "linguistic_accuracy": None,
                    "reference_bsl": None,
                    "qualified_reviewer": None,
                }
                with path.open("a", encoding="utf-8") as output:
                    output.write(json.dumps(record, ensure_ascii=False) + "\n")
                    output.flush()
                self.stdout.write(
                    json.dumps(
                        {
                            "input": item["id"],
                            "mode": mode,
                            "schema_valid": doc["model_output_valid"],
                            "provider_error": doc["provider_error"],
                            "seconds": record["wall_seconds"],
                        }
                    )
                )
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        summary = {
            mode: {
                "runs": sum(r["mode"] == mode for r in records),
                "valid_model_outputs": sum(
                    r["mode"] == mode and r["model_schema_valid"] is True for r in records
                ),
                "failed_or_blocked": sum(
                    r["mode"] == mode and r["model_schema_valid"] is not True for r in records
                ),
                "total_wall_seconds": sum(r["wall_seconds"] for r in records if r["mode"] == mode),
                "linguistic_accuracy": None,
            }
            for mode in ("A", "B", "C", "D")
        }
        (root / "model-comparison.json").write_text(
            json.dumps(
                {
                    "fingerprint": fingerprint,
                    "modes": summary,
                    "authoritative_bsl_references": 0,
                    "training_performed": False,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        self.stdout.write(json.dumps(summary))
