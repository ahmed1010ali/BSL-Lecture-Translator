from django.core.exceptions import PermissionDenied
from processing.motion import motion_quality
from processing.synthetic_motion import fixture_motion
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import MotionAsset, Usage
from .motion_provider import PrecomputedMotionProvider, require_motion_use


@api_view(["GET"])
@permission_classes([AllowAny])
def synthetic_motion(request):
    document = fixture_motion()
    response = Response({"document": document, "quality": motion_quality(document)})
    response["Cache-Control"] = "no-store"
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def authorised_motions(request):
    rows = []
    for asset in MotionAsset.objects.filter(verification="decoded_json").select_related(
        "licence", "dataset__media_licence"
    )[:100]:
        try:
            require_motion_use(asset, Usage.STORAGE)
            require_motion_use(asset, Usage.VISUALISATION)
        except PermissionDenied:
            continue
        rows.append(
            {
                "id": asset.pk,
                "source_id": asset.source_id,
                "signed_language": asset.signed_language,
                "format": asset.source_format,
            }
        )
    response = Response({"assets": rows})
    response["Cache-Control"] = "no-store"
    return response


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def motion_document(request, pk):
    from django.shortcuts import get_object_or_404

    asset = get_object_or_404(
        MotionAsset.objects.select_related("dataset__media_licence", "licence"), pk=pk
    )
    try:
        payload = PrecomputedMotionProvider().preview(asset)
    except ValueError:
        return Response(
            {
                "error": {
                    "code": "motion_not_decoded",
                    "message": "No verified landmark decoder output available.",
                }
            },
            status=409,
            headers={"Cache-Control": "no-store"},
        )
    response = Response(payload)
    response["Cache-Control"] = "no-store"
    return response
