"""Import one explicitly audited CC-BY article paraphrase, not a corpus or approved example."""

import hashlib
import json
from pathlib import Path

from catalogue.models import Decision, Licence, LicencePermission, Usage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from studio.models import LinguisticResource

TEXT = (
    "BSL clause negation in this study often combines manual signs with headshakes and mouth "
    "gestures. Headshake-only negation was infrequent in the analysed conversations. Realisation "
    "varies with discourse and signer/social context. For an English negative clause, preserve "
    "the intended negative scope and ask a qualified BSL reviewer to choose appropriate manual "
    "and non-manual forms. This reference supplies no sentence translation, sign identifiers or "
    "universal word-order rule."
)


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("evidence_directory")
        parser.add_argument("evidence_manifest")

    @transaction.atomic
    def handle(self, *args, **options):
        root = Path(options["evidence_directory"])
        manifest = json.loads(Path(options["evidence_manifest"]).read_text())
        for name in ("source", "licence"):
            if (
                hashlib.sha256((root / f"{name}.html").read_bytes()).hexdigest()
                != manifest[name]["sha256"]
            ):
                raise ValueError("Changed source/licence evidence")
        if b"creativecommons.org/licenses/by/4.0" not in (root / "source.html").read_bytes():
            raise ValueError("Exact article licence evidence missing")
        if manifest["licence"]["url"] != "https://creativecommons.org/licenses/by/4.0/":
            raise ValueError("Unexpected licence evidence")
        now = timezone.now()
        licence, created = Licence.objects.get_or_create(
            key="phase40-negation-text-ccby4",
            defaults={
                "name": "CC BY 4.0 — selected article text/paraphrase only",
                "scope": "linguistic",
                "source_url": manifest["source"]["url"],
                "evidence_sha256": manifest["licence"]["sha256"],
                "evidence": [manifest],
                "reviewed_at": now,
                "attribution": (
                    "Hodge, Winter, Schembri & Cormier (2025), Open Linguistics 11(1), 20250063. "
                    "DOI 10.1515/opli-2025-0063. CC BY 4.0. Adaptation: short English research "
                    "paraphrase by this project."
                ),
                "conditions": (
                    "Attribution and adaptation notice; text only; "
                    "no corpus recordings or participant assets."
                ),
            },
        )
        if created:
            for use in Usage.values:
                LicencePermission.objects.create(
                    licence=licence,
                    usage=use,
                    decision=Decision.ALLOWED
                    if use in (Usage.STORAGE, Usage.RESEARCH, Usage.DERIVATIVES)
                    else Decision.UNKNOWN,
                    rationale="Verified CC BY article-text grant"
                    if use in (Usage.STORAGE, Usage.RESEARCH, Usage.DERIVATIVES)
                    else "Use not audited; no recording or model-training clearance inferred",
                    evidence_url=manifest["licence"]["url"],
                    evidence_text="Institutional article record explicitly links CC BY 4.0",
                    asset_scope="Selected article text/paraphrase, no corpus payload",
                    conditions=(
                        "CC BY attribution/change notice; research remains private in this phase"
                    ),
                    attribution_requirements=licence.attribution,
                    reviewer="Technical source/licence audit; not linguistic qualification",
                    verified_at=now,
                )
        resource, new = LinguisticResource.objects.get_or_create(
            key="hodge-2025-negation-summary-v1",
            defaults={
                "title": "BSL negation research reference — Hodge et al. 2025",
                "kind": "grammar",
                "text": TEXT,
                "content_sha256": hashlib.sha256(TEXT.encode()).hexdigest(),
                "source_url": "https://doi.org/10.1515/opli-2025-0063",
                "licence": licence,
                "shared": True,
                "source_audited": True,
                "provenance": {
                    "source_evidence": manifest["source"],
                    "adaptation": (
                        "Project-authored English paraphrase; not a BSL translation example"
                    ),
                    "qualified_bsl_review": None,
                    "corpus_media_imported": False,
                    "training_allowed_in_this_phase": False,
                },
            },
        )
        if resource.content_sha256 != hashlib.sha256(TEXT.encode()).hexdigest():
            raise ValueError("Existing resource version differs; do not overwrite provenance")
        self.stdout.write(
            json.dumps(
                {
                    "reference_imported": new,
                    "resource_id": resource.pk,
                    "approved_translation_examples": 0,
                }
            )
        )
