"""Bind an existing reviewed licence to an exact local recording; issue no permissions."""

import json
import re
from pathlib import Path

from catalogue.models import Licence, Usage
from catalogue.rights import require_permission
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from studio.models import LectureAuthorisation


class Command(BaseCommand):
    help = "Record an existing file-specific capture permission review; never invent a grant"

    def add_arguments(self, parser):
        parser.add_argument("manifest")

    def handle(self, *args, **options):
        data = json.loads(Path(options["manifest"]).read_text(encoding="utf-8"))
        if (
            not re.fullmatch("[a-f0-9]{64}", data.get("video_sha256", ""))
            or not data.get("evidence", "").strip()
            or not data.get("reviewer", "").strip()
            or data.get("terms_accepted") is not True
        ):
            raise ValueError("Written file-specific recording/participant/terms review required")
        licence = Licence.objects.get(key=data["licence_key"])
        for use in (Usage.STORAGE, Usage.RESEARCH, Usage.PRIVACY):
            require_permission(licence, use, scope="media")
        owner = get_user_model().objects.get(username=data["owner_username"])
        grant = LectureAuthorisation.objects.filter(video_sha256=data["video_sha256"]).first()
        if grant and grant.owner_id != owner.pk:
            raise ValueError("Existing recording review belongs to another owner")
        grant, _ = LectureAuthorisation.objects.update_or_create(
            video_sha256=data["video_sha256"],
            defaults={
                "owner": owner,
                "licence": licence,
                "evidence": data["evidence"],
                "reviewer": data["reviewer"],
                "reviewed_at": timezone.now(),
                "terms_accepted": True,
            },
        )
        self.stdout.write(
            json.dumps(
                {
                    "review_registered": grant.pk,
                    "capture_permissions": "checked separately at every operation",
                }
            )
        )
