import json

from catalogue.models import Decision, Licence, LicencePermission, Usage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from studio.models import AvatarAsset
from studio.phase31 import MPFB_SHA, freeze_avatar
from studio.rights import require_avatar


class Command(BaseCommand):
    help = "Freeze and register the audited CC0 educator, preserving previous versions"

    def add_arguments(self, parser):
        parser.add_argument(
            "--calibration-preview",
            action="store_true",
            help=(
                "Publish verified upper-body video and live calibration GLBs "
                "while other offline previews render"
            ),
        )

    @transaction.atomic
    def handle(self, *args, **options):
        base, manifest, sha = freeze_avatar(require_all_videos=not options["calibration_preview"])
        evidence = manifest["rig_source"]["asset_licence"]
        licence, _ = Licence.objects.update_or_create(
            key="makehuman-system-cc0-avatar",
            defaults={
                "name": "MakeHuman core/system assets — CC0 1.0 (generic educator)",
                "scope": "avatar",
                "source_url": evidence["url"],
                "evidence_sha256": evidence["sha256"],
                "evidence": [evidence],
                "attribution": (
                    "MakeHuman Community; system assets by Data Collection AB, "
                    "Joel Palmius and Jonas Hauquier"
                ),
                "conditions": (
                    "Audited generic CC0 character only; "
                    "no human signing, identity or lecture rights granted"
                ),
                "reviewed_at": timezone.now(),
            },
        )
        for usage in Usage.values:
            allowed = usage in (
                Usage.RESEARCH,
                Usage.EDUCATION,
                Usage.COMMERCIAL,
                Usage.DERIVATIVES,
                Usage.AVATAR_DISTRIBUTION,
            )
            LicencePermission.objects.update_or_create(
                licence=licence,
                usage=usage,
                defaults={
                    "decision": Decision.ALLOWED if allowed else Decision.UNKNOWN,
                    "rationale": "CC0 copyright permission for the selected avatar assets"
                    if allowed
                    else "Outside avatar copyright review",
                    "evidence_url": evidence["url"],
                    "evidence_text": evidence["text"],
                    "asset_scope": (
                        "Generic MakeHuman core + male_casualsuit01 + high-poly eyes "
                        "+ eyebrow001 + short02 + teeth_base"
                    ),
                    "conditions": licence.conditions,
                    "verified_at": timezone.now(),
                    "reviewer": "Phase 3.1 source/archive/per-asset audit",
                    "legal_domain": "copyright",
                },
            )
        avatar, _ = AvatarAsset.objects.update_or_create(
            slug=f"educator-phase31-{manifest['cache_key'][:12]}",
            defaults={
                "name": (
                    "Professional educator — complete visual-review set (1080p)"
                    if manifest["acceptance_videos_complete"]
                    else "Professional educator — calibration preview (1080p)"
                ),
                "source_url": "https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html",
                "source_sha256": MPFB_SHA,
                "licence": licence,
                "manifest": manifest,
                "glb_path": f"{base}/clips/upper-body/exercise.glb",
                "clip_path": f"{base}/clips/upper-body/alpha.mov",
                "sha256": sha,
                "verification": "verified_synthetic",
            },
        )
        require_avatar(avatar)
        self.stdout.write(
            json.dumps(
                {
                    "avatar_id": avatar.pk,
                    "version": manifest["cache_key"],
                    "exercises": len(manifest["joint_exercises"]),
                    "acceptance_videos_complete": manifest["acceptance_videos_complete"],
                }
            )
        )
