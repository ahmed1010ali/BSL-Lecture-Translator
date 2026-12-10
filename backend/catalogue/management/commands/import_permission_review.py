"""Operator-supplied review, never an automatic Creative Commons -> all-rights grant."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from catalogue.http import file_sha256
from catalogue.models import Decision, Licence, LicencePermission, Usage


class Command(BaseCommand):
    help = "Record an authorised written rights review; does not accept terms for assets."

    def add_arguments(self, parser):
        parser.add_argument("path", type=Path)
        parser.add_argument("--attest-authorised-review", action="store_true")

    @transaction.atomic
    def handle(self, *args, **options):
        if not options["attest_authorised_review"]:
            raise CommandError("An authorised operator must attest to the supplied written review")
        data = json.loads(options["path"].read_text(encoding="utf-8"))
        evidence = (options["path"].parent / data["evidence_file"]).resolve()
        if (
            evidence.stat().st_size > 10 * 1024 * 1024
            or file_sha256(evidence) != data["evidence_sha256"]
        ):
            raise CommandError("Written evidence hash/size mismatch")
        rows = data["permissions"]
        if {row["usage"] for row in rows} != set(Usage.values) or len(rows) != len(Usage.values):
            raise CommandError("Exactly one explicit decision for every permission is required")
        for row in rows:
            if (
                row["decision"] not in Decision.values
                or not parse_datetime(row["verified_at"])
                or any(
                    not row.get(field)
                    for field in (
                        "evidence_url",
                        "evidence_text",
                        "asset_scope",
                        "conditions",
                        "reviewer",
                    )
                )
            ):
                raise CommandError(
                    "Each permission needs status, scope, evidence, conditions and reviewer/date"
                )
        if data["scope"] not in {"metadata", "media", "motion"}:
            raise CommandError("Separate metadata/media review documents are required")
        licence, _ = Licence.objects.get_or_create(
            key=data["key"],
            defaults={
                "name": data["name"],
                "scope": data["scope"],
                "source_url": data["source_url"],
                "evidence": [
                    {"reference": data["permission_reference"], "sha256": data["evidence_sha256"]}
                ],
                "reviewed_at": parse_datetime(rows[0]["verified_at"]),
                "attribution": data["attribution"],
                "conditions": data["conditions"],
            },
        )
        if licence.scope != data["scope"]:
            raise CommandError("Cannot change licence scope")
        licence.evidence = [
            {"reference": data["permission_reference"], "sha256": data["evidence_sha256"]}
        ]
        licence.evidence_sha256 = data["evidence_sha256"]
        licence.reviewed_at = parse_datetime(rows[0]["verified_at"])
        licence.source_url, licence.conditions = data["source_url"], data["conditions"]
        licence.attribution = data["attribution"]
        licence.save()
        for row in rows:
            values = {
                key: row.get(key, "")
                for key in (
                    "decision",
                    "evidence_url",
                    "evidence_text",
                    "asset_scope",
                    "conditions",
                    "reviewer",
                    "sharealike",
                    "attribution_requirements",
                )
            }
            values.update(
                rationale=row["evidence_text"],
                verified_at=parse_datetime(row["verified_at"]),
                legal_domain="privacy" if row["usage"] == Usage.PRIVACY else "copyright",
            )
            LicencePermission.objects.update_or_create(
                licence=licence, usage=row["usage"], defaults=values
            )
        self.stdout.write(
            "Recorded explicit review; no assets downloaded and no contractual acceptance inferred"
        )
