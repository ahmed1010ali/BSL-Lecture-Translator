"""Guarded local batch interface; manifests carry immutable sources, never permission grants."""

import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from studio.capture.batch import run_batch
from studio.capture.modes import MODES
from studio.models import AvatarAsset


class Command(BaseCommand):
    help = "Extract a reviewed private source or batch using existing exact-file permissions"

    def add_arguments(self, parser):
        parser.add_argument("manifest", type=Path)
        parser.add_argument("--owner", required=True)
        parser.add_argument("--mode", choices=MODES, default="extract")
        parser.add_argument("--avatar-id", type=int)
        parser.add_argument(
            "--normalise",
            action="store_true",
            help="Retain raw observations and add canonical reduced-geometry motion",
        )

    def handle(self, *args, **options):
        path = options["manifest"]
        if not 0 < path.stat().st_size <= 1024**2:
            raise CommandError("Batch manifest must be at most one MiB")
        owner = get_user_model().objects.get(username=options["owner"], is_active=True)
        avatar = AvatarAsset.objects.get(pk=options["avatar_id"]) if options["avatar_id"] else None
        result = run_batch(
            json.loads(path.read_text(encoding="utf-8-sig")),
            owner=owner,
            mode=options["mode"],
            avatar=avatar,
            normalise_motion=options["normalise"],
            progress=lambda row: self.stdout.write(json.dumps(row)),
        )
        if any(r["status"] != "complete" for r in result["entries"]):
            raise CommandError("One or more files failed; inspect the private batch receipt")
