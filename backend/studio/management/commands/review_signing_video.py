"""Record an existing exact-file grant. This command never creates licence permissions."""

import json
import re
from pathlib import Path

from catalogue.models import Licence
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from studio.models import SigningVideoAuthorisation
from studio.signing.rights import require_grant


class Command(BaseCommand):
    help = "Register existing documented signing-video rights from a private JSON manifest"

    def add_arguments(self, parser):
        parser.add_argument("manifest")

    def handle(self, *args, **options):
        value = json.loads(Path(options["manifest"]).read_text(encoding="utf-8"))
        if (
            not re.fullmatch("[a-f0-9]{64}", value["video_sha256"])
            or value.get("terms_accepted") is not True
        ):
            raise ValueError("Exact-file written permission required")
        grant = SigningVideoAuthorisation(
            owner=get_user_model().objects.get(username=value["owner_username"]),
            video_sha256=value["video_sha256"],
            source_type=value["source_type"],
            declared_language=value["declared_language"],
            licence=Licence.objects.get(key=value["licence_key"]),
            evidence=value["evidence"],
            reviewer=value["reviewer"],
            reviewed_at=timezone.now(),
            terms_accepted=True,
            provenance=value["provenance"],
        )
        require_grant(grant, composing=True)
        grant.save()
        self.stdout.write(
            json.dumps({"grant_id": grant.pk, "scope": "exact-file private use only"})
        )
