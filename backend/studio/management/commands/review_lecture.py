import json

from catalogue.models import Licence, Usage
from catalogue.rights import require_permission
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from studio.models import LectureAuthorisation


class Command(BaseCommand):
    help = (
        "Register existing written recording permissions; does not create or infer a licence grant"
    )

    def add_arguments(self, parser):
        parser.add_argument("manifest")

    def handle(self, *args, **options):
        import re
        from pathlib import Path

        value = json.loads(Path(options["manifest"]).read_text(encoding="utf-8"))
        if (
            not re.fullmatch("[a-f0-9]{64}", value["video_sha256"])
            or not value["evidence"].strip()
            or not value["reviewer"].strip()
            or value.get("terms_accepted") is not True
        ):
            raise ValueError("Written file-specific permission review is required")
        licence = Licence.objects.get(key=value["licence_key"])
        for use in (
            Usage.STORAGE,
            Usage.RESEARCH,
            Usage.PRIVACY,
            Usage.DERIVATIVES,
            Usage.REDISTRIBUTION,
        ):
            require_permission(licence, use, scope="media")
        grant, _ = LectureAuthorisation.objects.update_or_create(
            video_sha256=value["video_sha256"],
            defaults={
                "owner": get_user_model().objects.get(username=value["owner_username"]),
                "licence": licence,
                "evidence": value["evidence"],
                "reviewer": value["reviewer"],
                "terms_accepted": True,
                "reviewed_at": timezone.now(),
            },
        )
        self.stdout.write(json.dumps({"review_registered": grant.pk}))
