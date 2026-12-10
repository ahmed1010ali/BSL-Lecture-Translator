import logging
import time
import uuid

from .errors import json_error

logger = logging.getLogger(__name__)


class RequestLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = time.monotonic()
        request.request_id = uuid.uuid4().hex
        response = self.get_response(request)
        if (
            request.path.startswith("/api/")
            and response.status_code >= 400
            and "application/json" not in response.get("Content-Type", "")
        ):
            allowed = response.get("Allow")
            response = json_error(response.status_code, request.request_id)
            if allowed:
                response["Allow"] = allowed
        response["X-Request-ID"] = request.request_id
        if request.path.startswith("/api/health/"):
            response["Cache-Control"] = "no-store"
        elif request.path.startswith("/api/studio/translation/"):
            response["Cache-Control"] = "private, no-store"
        match = getattr(request, "resolver_match", None)
        logger.info(
            "http_request",
            extra={
                "request_id": request.request_id,
                "method": request.method,
                "route": getattr(match, "route", None) or "unmatched",
                "status_code": response.status_code,
                "duration_ms": round((time.monotonic() - started) * 1000, 1),
            },
        )
        return response
