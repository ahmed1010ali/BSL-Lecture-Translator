"""Published copyright evidence only; no third-party or participant permission invented."""

from django.utils import timezone

from .models import Decision, Licence, LicencePermission, Usage

URL = "https://huggingface.co/datasets/SignerX/SignVerse-2M"
REVISION = "0c7e956a8471acad3a9cebaeb66bb23bf5deaafa"
CARD = f"{URL}/blob/{REVISION}/README.md"
CARD_SHA256 = "c187b6dbac4fdfa89b218f0d599dfe4c32dc22009841f1aaf2eea5f28cedf358"
ATTRIBUTION = "Fang, Zhong, Zhang and Metaxas (2026), SignVerse-2M, arXiv:2605.01720; CC BY-NC 4.0."


def seed_signverse_licences():
    profiles = {}
    for scope in ("metadata", "media", "motion"):
        licence, _ = Licence.objects.get_or_create(
            key=f"signverse-{scope}",
            defaults={
                "scope": scope,
                "name": f"SignVerse {scope} scope audit",
                "source_url": CARD,
                "evidence_sha256": CARD_SHA256,
                "evidence": [
                    {"url": CARD, "sha256": CARD_SHA256},
                    {"url": "https://creativecommons.org/licenses/by-nc/4.0/legalcode.en"},
                ],
                "attribution": ATTRIBUTION,
                "conditions": (
                    "Derived keypoints/structured subtitle metadata: CC BY-NC 4.0, attribution and "
                    "change notices, noncommercial use only. Original video/platform rights are "
                    "not conveyed. Participant/privacy and source derivative rights unresolved. "
                    "No institutional terms/use-context acceptance supplied."
                ),
                "reviewed_at": timezone.now(),
            },
        )
        metadata_allowed = {Usage.METADATA, Usage.RESEARCH, Usage.EDUCATION, Usage.STORAGE}
        motion_allowed = {
            Usage.RESEARCH,
            Usage.EDUCATION,
            Usage.DOWNLOAD,
            Usage.STORAGE,
            Usage.TRAINING,
            Usage.RECONSTRUCTION,
            Usage.RETARGET,
            Usage.DERIVATIVES,
            Usage.AVATAR_DISTRIBUTION,
            Usage.VISUALISATION,
            Usage.MOTION_REDISTRIBUTION,
        }
        for usage in Usage.values:
            allowed = (scope == "metadata" and usage in metadata_allowed) or (
                scope == "motion" and usage in motion_allowed
            )
            decision = Decision.ALLOWED if allowed else Decision.UNKNOWN
            if scope in {"metadata", "motion"} and usage == Usage.COMMERCIAL:
                decision = Decision.PROHIBITED
            LicencePermission.objects.get_or_create(
                licence=licence,
                usage=usage,
                defaults={
                    "decision": decision,
                    "rationale": (
                        "Derived-data copyright grant only, conditional on noncommercial use; "
                        "inherited source and privacy gates still apply."
                        if allowed
                        else "Commercial use excluded by NC licence."
                        if decision == Decision.PROHIBITED
                        else "No original/participant rights established by this scope."
                    ),
                    "evidence_url": CARD,
                    "evidence_text": (
                        "Derived pose/structured metadata CC BY-NC 4.0; "
                        "original video rights not conveyed."
                    ),
                    "asset_scope": f"SignVerse {REVISION}, {scope}; file matching unverified",
                    "conditions": licence.conditions,
                    "attribution_requirements": ATTRIBUTION,
                    "sharealike": "",
                    "verified_at": licence.reviewed_at,
                    "reviewer": "Automated document audit; no institutional/participant grant",
                    "legal_domain": "privacy" if usage == Usage.PRIVACY else "copyright",
                },
            )
        profiles[scope] = licence
    return profiles
