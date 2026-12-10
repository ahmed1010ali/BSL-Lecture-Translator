import json

from catalogue.models import Decision, Licence, LicencePermission, Usage
from django.core.management.base import BaseCommand
from django.utils import timezone

from studio.models import AvatarAsset
from studio.pipeline import render_avatar
from studio.storage import digest, private_path, root


class Command(BaseCommand):
    help = "Render and register the audited CC0 generic avatar using only original synthetic motion"

    def add_arguments(self, parser):
        parser.add_argument("--render", action="store_true")
        parser.add_argument("--resolution", type=int, choices=(720, 1080), default=720)
        parser.add_argument("--fps", type=int, default=12)

    def handle(self, *args, **options):
        resolution, fps = options["resolution"], options["fps"]
        if options["render"]:
            result = render_avatar(root(), resolution, fps)
            self.stdout.write(json.dumps({"avatar_render": result}, indent=2))
        source = json.loads(private_path("avatar/source-manifest.json").read_text())
        for name, expected in source["files"].items():
            if digest(private_path(f"avatar/source/{name}")) != expected:
                raise ValueError("Source avatar dependency changed")
        if (
            source["archive_sha256"]
            != "fdbf1804c90dfc1ea03e992bff7da2dfd1a79318e13270a660180f9308455f40"
        ):
            raise ValueError("Avatar is outside the audited release")
        licence, _ = Licence.objects.update_or_create(
            key="quaternius-base-cc0-avatar",
            defaults={
                "name": "Quaternius Universal Base Characters Standard — CC0 1.0",
                "scope": "avatar",
                "source_url": source["source"],
                "evidence_sha256": source["licence_sha256"],
                "evidence": [
                    {
                        "url": source["source"],
                        "text": "CC0 1.0 Universal Public Domain Dedication",
                        "local_license_sha256": source["licence_sha256"],
                    }
                ],
                "attribution": (
                    "Generic character by Quaternius; "
                    "original technical morphs and animation by this project"
                ),
                "conditions": (
                    "Only the audited generic fictional asset; "
                    "no participant motion or identity rights granted"
                ),
                "reviewed_at": timezone.now(),
            },
        )
        permitted = (
            Usage.RESEARCH,
            Usage.EDUCATION,
            Usage.COMMERCIAL,
            Usage.DERIVATIVES,
            Usage.AVATAR_DISTRIBUTION,
        )
        for use in Usage.values:
            allowed = use in permitted
            LicencePermission.objects.update_or_create(
                licence=licence,
                usage=use,
                defaults={
                    "decision": Decision.ALLOWED if allowed else Decision.UNKNOWN,
                    "rationale": "CC0 generic avatar copyright permission"
                    if allowed
                    else "Outside this asset review",
                    "evidence_url": source["source"],
                    "evidence_text": "CC0 1.0 Universal Public Domain Dedication",
                    "asset_scope": source["selected"],
                    "conditions": licence.conditions,
                    "verified_at": timezone.now(),
                    "reviewer": "Phase 3 source-and-archive audit",
                    "legal_domain": "copyright",
                },
            )
        base = f"avatar/{resolution}-{fps}"
        pointer = private_path(f"{base}/current.json")
        if pointer.exists():
            base = json.loads(pointer.read_text())["relative_directory"]
        rig = json.loads(private_path(f"{base}/rig-manifest.json").read_text())
        cache = json.loads(private_path(f"{base}/cache.json").read_text())
        for name, expected in cache["files"].items():
            if digest(private_path(f"{base}/{name}")) != expected:
                raise ValueError("Rendered avatar asset changed")
        avatar, _ = AvatarAsset.objects.update_or_create(
            slug=f"quaternius-technical-{resolution}-{fps}-{cache['key'][:12]}",
            defaults={
                "name": f"Quaternius technical joint exercise ({resolution}p / {fps}fps)",
                "source_url": source["source"],
                "source_sha256": source["archive_sha256"],
                "licence": licence,
                "manifest": {
                    "source_manifest": source,
                    "rig": rig,
                    "render_metrics": cache["metrics"],
                    "cache_key": cache["key"],
                    "alpha_clip_sha256": cache["files"]["alpha.mov"],
                    "preview_sha256": cache["files"]["avatar.mp4"],
                },
                "glb_path": f"{base}/exercise.glb",
                "clip_path": f"{base}/alpha.mov",
                "sha256": digest(private_path(f"{base}/exercise.glb")),
                "verification": "verified_synthetic",
            },
        )
        self.stdout.write(json.dumps({"avatar_id": avatar.pk, "verification": avatar.verification}))
