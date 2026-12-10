from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .media import database_audit
from .models import Dataset, SignEntry, Usage
from .rights import require_permission


def licence_payload(licence):
    return {
        "name": licence.name,
        "scope": licence.scope,
        "source_url": licence.source_url,
        "evidence_sha256": licence.evidence_sha256,
        "conditions": licence.conditions,
        "attribution": licence.attribution,
        "permissions": {
            item.usage: {
                "decision": item.decision,
                "rationale": item.rationale,
                "evidence_url": item.evidence_url,
                "evidence_text": item.evidence_text,
                "asset_scope": item.asset_scope,
                "legal_domain": item.legal_domain,
                "conditions": item.conditions,
                "attribution_requirements": item.attribution_requirements,
                "sharealike": item.sharealike,
                "verified_at": item.verified_at,
                "reviewer": item.reviewer,
            }
            for item in licence.permissions.all()
        },
    }


@api_view(["GET"])
@permission_classes([AllowAny])
def datasets(request):
    """Read-only aggregate audit data; no local paths, binary media or mutations."""
    output = []
    for dataset in (
        Dataset.objects.select_related("metadata_licence", "media_licence")
        .prefetch_related("metadata_licence__permissions", "media_licence__permissions")
        .order_by("slug")
    ):
        if dataset.provider == "custom" and not request.user.is_authenticated:
            continue
        require_permission(dataset.metadata_licence, Usage.RESEARCH, scope="metadata")
        preview = list(
            dataset.entries.filter(is_pilot=True)
            .order_by("id")
            .values("upstream_id", "english_label", "normalized_label")[:10]
        )
        output.append(
            {
                "slug": dataset.slug,
                "name": dataset.name,
                "version": dataset.version,
                "signed_language": dataset.signed_language,
                "source_url": dataset.source_url,
                "metadata_url": dataset.metadata_url,
                "source_sha256": dataset.source_sha256,
                "normalized_sha256": dataset.normalized_sha256,
                "source_revision": dataset.source_revision,
                "imported_at": dataset.imported_at,
                "statistics": database_audit(dataset),
                "pilot_preview": preview,
                "metadata_licence": licence_payload(dataset.metadata_licence),
                "media_licence": licence_payload(dataset.media_licence),
            }
        )
    response = Response(
        {
            "active_phase": 2,
            "datasets": output,
            "note": (
                "Metadata audit only. Reachability is not permission; "
                "no BSL translation is provided."
            ),
        }
    )
    response["Cache-Control"] = "no-store"
    return response


@api_view(["GET"])
@permission_classes([AllowAny])
def dictionary_search(request):
    query = request.query_params.get("q", "").strip()
    if not 1 <= len(query) <= 100:
        return Response(
            {"results": [], "note": "Enter 1–100 characters; labels are not BSL translations."}
        )
    results = []
    datasets = Dataset.objects.select_related("metadata_licence").prefetch_related(
        "metadata_licence__permissions"
    )
    provider = request.query_params.get("provider")
    if provider:
        datasets = datasets.filter(provider=provider)
    for dataset in datasets:
        if dataset.provider == "custom" and not request.user.is_authenticated:
            continue
        require_permission(dataset.metadata_licence, Usage.RESEARCH, scope="metadata")
        entries = SignEntry.objects.filter(
            dataset=dataset, english_label__icontains=query
        ).order_by("english_label")[:20]
        results.extend(
            {
                "dataset": dataset.slug,
                "provider": dataset.provider,
                "id": entry.upstream_id,
                "english_label": entry.english_label,
                "bsl_gloss": entry.bsl_gloss,
                "linguistic_status": "not_validated",
            }
            for entry in entries
        )
        if len(results) >= 20:
            break
    response = Response(
        {"results": results[:20], "note": "Source labels, not verified BSL translation."}
    )
    response["Cache-Control"] = "no-store"
    return response
