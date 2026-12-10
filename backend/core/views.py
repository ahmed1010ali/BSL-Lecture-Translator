from django.conf import settings
from django.db import connections
from django.db.utils import DatabaseError
from redis import Redis
from redis.exceptions import RedisError
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .health import service_snapshot


@api_view(["GET"])
@permission_classes([AllowAny])
def live(request):
    return Response({"status": "ok"})


@api_view(["GET"])
@permission_classes([AllowAny])
def ready(request):
    """Probe infrastructure only; never expose credentials or raw exception text."""
    checks = {"database": False, "redis": False}
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            checks["database"] = cursor.fetchone()[0] == 1
    except DatabaseError:
        pass
    try:
        with Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=2,
            socket_timeout=2,
        ) as client:
            checks["redis"] = bool(client.ping())
    except (RedisError, OSError):
        pass
    healthy = all(checks.values())
    return Response(
        {"status": "ready" if healthy else "unavailable", "checks": checks},
        status=200 if healthy else 503,
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def system_status(request):
    return Response(
        {
            "name": "BSL Lecture Translator",
            "phase": 1,
            "active_phase": 4,
            "signed_language": "bfi",
            "translation_available": False,
            "review_required": True,
            "message": (
                "Technical avatar animation and authorised lecture compositing are available. "
                "Private local translation research is available; validated BSL translation "
                "and learner publication remain unavailable."
            ),
        }
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def services(request):
    snapshot = service_snapshot()
    return Response(snapshot, status=200 if snapshot["status"] == "healthy" else 503)
