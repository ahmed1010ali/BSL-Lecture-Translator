"""Every stage rechecks actual file-specific grants and denies absent/unknown permissions."""

from catalogue.models import Usage
from catalogue.rights import require_permission
from django.core.exceptions import PermissionDenied

from studio.rights import require_avatar
from studio.storage import digest, private_path

CAPTURE_USES = (Usage.MOTION, Usage.RETARGET, Usage.DERIVATIVES, Usage.VISUALISATION)


def require_capture(session, *, extracting=False, exporting=None, verify_file=False):
    grant = session.authorisation
    if (
        grant.video_sha256 != session.source_sha256
        or grant.owner_id != session.owner_id
        or not grant.terms_accepted
        or not grant.evidence.strip()
        or not grant.reviewer.strip()
        or not grant.reviewed_at
    ):
        raise PermissionDenied("Capture requires reviewed file-specific recording permission")
    uses = (Usage.STORAGE, Usage.RESEARCH, Usage.PRIVACY)
    if extracting or (exporting and exporting != "original"):
        uses += CAPTURE_USES
        require_avatar(session.avatar)
        if session.avatar.manifest.get("profile_version") != "phase31":
            raise PermissionDenied("Select the approved MakeHuman educator")
    if exporting == "motion":
        uses += (Usage.MOTION_REDISTRIBUTION,)
    elif exporting == "avatar":
        uses += (Usage.AVATAR_DISTRIBUTION,)
    elif exporting == "comparison":
        uses += (Usage.AVATAR_DISTRIBUTION, Usage.REDISTRIBUTION)
    elif exporting == "motion_avatar":
        uses += (Usage.MOTION_REDISTRIBUTION, Usage.AVATAR_DISTRIBUTION)
    elif exporting == "original":
        uses += (Usage.REDISTRIBUTION,)
    for use in set(uses):
        require_permission(grant.licence, use, scope="media")
    if verify_file and digest(private_path(session.source_path)) != session.source_sha256:
        raise PermissionDenied("Recording content changed")
