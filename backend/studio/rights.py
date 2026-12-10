"""Avatar copyright never grants rights to lecture recordings or human motion."""

from catalogue.models import Usage
from catalogue.rights import require_permission
from django.core.exceptions import PermissionDenied

from .storage import digest, private_path


def require_avatar(avatar):
    for usage in (Usage.RESEARCH, Usage.EDUCATION, Usage.DERIVATIVES, Usage.AVATAR_DISTRIBUTION):
        require_permission(avatar.licence, usage, scope="avatar")
    if avatar.verification != "verified_synthetic" or not avatar.manifest.get("source_manifest"):
        raise PermissionDenied("Avatar requires verified provenance")
    if not avatar.manifest.get("alpha_clip_sha256"):
        raise PermissionDenied("Avatar clip integrity evidence is missing")
    if avatar.manifest.get("profile_version") == "phase31":
        if not avatar.manifest.get("rig_validation", {}).get("valid"):
            raise PermissionDenied("Professional avatar requires a passing measured rig validation")


def require_lecture(lecture, *, exporting=False, verify_file=False):
    if lecture.origin == "generated_synthetic":
        # Only the internal generator can create ownerless fixtures; no API sets this origin.
        if not lecture.probe.get("synthetic_generator_receipt") or lecture.authorisation_id:
            raise PermissionDenied("Synthetic fixture provenance is missing")
    else:
        grant = lecture.authorisation
        if (
            not grant
            or grant.video_sha256 != lecture.source_sha256
            or not grant.terms_accepted
            or not grant.reviewer.strip()
            or not grant.evidence.strip()
            or grant.owner_id != lecture.owner_id
            or not grant.reviewed_at
        ):
            raise PermissionDenied("Recording needs a reviewed file-specific grant")
        uses = (Usage.STORAGE, Usage.RESEARCH)
        if exporting:
            uses += (Usage.DERIVATIVES, Usage.REDISTRIBUTION, Usage.PRIVACY)
        for usage in uses:
            require_permission(grant.licence, usage, scope="media")
    if verify_file and digest(private_path(lecture.source_path)) != lecture.source_sha256:
        raise PermissionDenied("Recording content changed")
