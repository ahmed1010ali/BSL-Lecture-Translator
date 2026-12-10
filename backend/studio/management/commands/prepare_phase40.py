"""Seed original English terminology/evaluation inputs, never BSL references or approval."""

import json

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from studio.models import TerminologyEntry
from studio.translation.data import TERMS, evaluation_set
from studio.translation.schema import DOCUMENT_SCHEMA, LABEL, PAYLOAD_SCHEMA


class Command(BaseCommand):
    def handle(self, *args, **options):
        created = 0
        for domain, terms in TERMS.items():
            for term, definition in terms.items():
                _, new = TerminologyEntry.objects.get_or_create(
                    key=slugify(domain + "-" + term),
                    defaults={
                        "domain": domain,
                        "term": term,
                        "definition": definition,
                        "provenance": {
                            "origin": "original English project glossary",
                            "bsl_reference": None,
                            "validated_bsl": False,
                        },
                    },
                )
                created += new
        root = settings.TRANSLATION_ROOT / "phase40"
        root.mkdir(parents=True, exist_ok=True)
        (root / "evaluation-inputs.json").write_text(
            json.dumps({"label": LABEL, "inputs": evaluation_set()}, indent=2) + "\n",
            encoding="utf-8",
        )
        (root / "provider-payload.schema.json").write_text(
            json.dumps(PAYLOAD_SCHEMA, indent=2) + "\n", encoding="utf-8"
        )
        (root / "translation.schema.json").write_text(
            json.dumps(DOCUMENT_SCHEMA, indent=2) + "\n", encoding="utf-8"
        )
        self.stdout.write(
            json.dumps(
                {"new_English_terms": created, "evaluation_inputs": 100, "bsl_references": 0}
            )
        )
