import json
from pathlib import Path

from django.core.management.base import BaseCommand

from catalogue.http import file_sha256
from catalogue.motion_provider import SignVerseProvider
from catalogue.signverse import REVISION, seed_signverse_licences

MANIFEST_SHA256 = "d7b7d5473491e3d3f7474c53f8afe734c6d3281be0c7f03a497ab586203b1c71"


class Command(BaseCommand):
    help = "Import measured bfi video-ID metadata only; no NPZ/tar/video payload is requested"

    def add_arguments(self, parser):
        parser.add_argument("path", type=Path)

    def handle(self, *args, **options):
        if file_sha256(options["path"]) != MANIFEST_SHA256:
            raise ValueError("Metadata manifest does not match the measured audit checksum")
        data = json.loads(options["path"].read_text(encoding="utf-8"))
        if data.get("revision") != REVISION:
            raise ValueError("Only the inspected SignVerse metadata revision is seeded")
        licences = seed_signverse_licences()
        dataset = SignVerseProvider().import_metadata(
            options["path"],
            metadata_licence=licences["metadata"],
            media_licence=licences["media"],
            motion_licence=licences["motion"],
        )
        self.stdout.write(
            f"Imported {dataset.motions.count()} BSL video references; 0 motion downloads"
        )
