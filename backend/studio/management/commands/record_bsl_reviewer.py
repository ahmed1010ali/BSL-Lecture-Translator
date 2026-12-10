"""Operator-only recording of actual reviewer credentials; no API can self-qualify."""

import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from studio.models import ReviewerQualification


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("manifest")

    def handle(self, *args, **options):
        data = json.loads(Path(options["manifest"]).read_text())
        user = get_user_model().objects.get(username=data["reviewer_username"], is_active=True)
        verifier = get_user_model().objects.get(
            username=data["verified_by_username"], is_staff=True, is_active=True
        )
        expires = parse_datetime(data["expires_at"])
        if (
            user == verifier
            or not isinstance(data.get("evidence"), str)
            or not data["evidence"].strip()
            or not expires
            or timezone.is_naive(expires)
            or expires <= timezone.now()
            or data.get("credentials_independently_checked") is not True
        ):
            raise ValueError(
                "Actual independently checked BSL credentials and future expiry required"
            )
        qualification, _ = ReviewerQualification.objects.update_or_create(
            user=user,
            defaults={
                "verified_by": verifier,
                "evidence": data["evidence"],
                "verified_at": timezone.now(),
                "expires_at": expires,
                "active": True,
                "synthetic_test_only": False,
                "fixture_sha256": "",
            },
        )
        self.stdout.write(
            json.dumps(
                {
                    "qualification_recorded": qualification.pk,
                    "scope": (
                        "private BSL representation review; "
                        "no media rights or production permission granted"
                    ),
                }
            )
        )
