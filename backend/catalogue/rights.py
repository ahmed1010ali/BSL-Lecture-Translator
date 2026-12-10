"""Explicit scope-aware permissions; absent/unknown/prohibited permissions deny use."""

from django.core.exceptions import PermissionDenied

from .models import Decision, Usage


def decision_for(licence, usage):
    if usage not in Usage.values:
        raise ValueError("Unknown permission type")
    return next(
        (item.decision for item in licence.permissions.all() if item.usage == usage),
        Decision.UNKNOWN,
    )


def require_permission(licence, usage, *, scope):
    if licence.scope != scope or decision_for(licence, usage) != Decision.ALLOWED:
        raise PermissionDenied(f"{usage} is not explicitly allowed for {scope}")
    if not licence.evidence or not licence.reviewed_at:
        raise PermissionDenied("Permission requires reviewed source evidence")
    if usage in Usage.values:
        row = next((p for p in licence.permissions.all() if p.usage == usage), None)
        if not row or not all(
            (
                row.evidence_url,
                row.evidence_text,
                row.asset_scope,
                row.conditions,
                row.verified_at,
                row.reviewer,
            )
        ):
            raise PermissionDenied("New permission requires per-decision evidence and reviewer")
        if usage == Usage.PRIVACY and row.legal_domain != "privacy":
            raise PermissionDenied("Copyright evidence cannot substitute for participant clearance")


def require_media_use(asset, usage):
    # Both collection-level and item-level restrictions apply. Metadata rights never qualify.
    require_permission(asset.variant.entry.dataset.media_licence, usage, scope="media")
    require_permission(asset.licence, usage, scope="media")


def require_operation(asset, usage):
    """Full operational gate: copyright, contract, scope and privacy are independent."""
    if asset.access_level not in {"open", "institution_owned"}:
        raise PermissionDenied("Restricted or unclassified asset access is blocked")
    if asset.variant.entry.dataset.provider == "custom":
        if usage not in asset.variant.raw_metadata.get("permission_scope", []):
            raise PermissionDenied("Use is absent from the recording-level permission scope")
    if asset.variant.entry.dataset.provider == "bslcorpus" and asset.activity not in {
        "lexical",
        "narrative",
    }:
        raise PermissionDenied("Only open lexical/narrative BSL Corpus assets are eligible")
    require_media_use(asset, usage)
    if not all(
        (
            asset.terms_status == Decision.ALLOWED,
            asset.terms_evidence,
            asset.terms_reviewer,
            asset.terms_verified_at,
        )
    ):
        raise PermissionDenied("Applicable contractual conditions have not been reviewed/accepted")
    # Download/storage for human review are distinct from biometric/derived use.
    if usage in {
        Usage.MOTION,
        Usage.TRAINING,
        Usage.RETARGET,
        Usage.DERIVATIVES,
        Usage.AVATAR_DISTRIBUTION,
        Usage.PRODUCTION,
        Usage.REDISTRIBUTION,
        Usage.RECONSTRUCTION,
        Usage.VISUALISATION,
        Usage.MOTION_REDISTRIBUTION,
    }:
        require_media_use(asset, Usage.PRIVACY)


def validate_derivative_release(asset, *, output_licence, attribution, changes):
    """Conservative implemented release option; no inference about model/software licences."""
    require_operation(asset, Usage.AVATAR_DISTRIBUTION)
    require_operation(asset, Usage.DERIVATIVES)
    if not attribution.strip() or not changes.strip():
        raise PermissionDenied("Release requires attribution and a modification notice")
    for licence in (asset.licence, asset.variant.entry.dataset.media_licence):
        row = licence.permissions.get(usage=Usage.DERIVATIVES)
        if row.sharealike and output_licence != "CC-BY-SA-4.0":
            raise PermissionDenied("This release path supports CC-BY-SA-4.0 adaptations only")
