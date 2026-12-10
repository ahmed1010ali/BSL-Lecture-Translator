import logging

from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

MESSAGES = {
    400: "The request is invalid.",
    401: "Authentication is required.",
    403: "You do not have permission to perform this action.",
    404: "API endpoint not found.",
    405: "This request method is not allowed.",
    415: "Unsupported content type.",
    429: "Too many requests. Try again later.",
    500: "An internal error occurred.",
}
logger = logging.getLogger(__name__)


def error_body(status, request_id):
    return {
        "error": {
            "code": f"http_{status}",
            "message": MESSAGES.get(status, "The request could not be completed."),
            "request_id": request_id,
        }
    }


def api_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    status = response.status_code if response is not None else 500
    request_id = getattr(context.get("request"), "request_id", None)
    if response is None:
        logger.error(
            "api_unhandled_error",
            extra={"request_id": request_id, "error_type": type(exc).__name__},
        )
        response = Response(status=500)
    response.data = error_body(status, request_id)
    return response


def json_error(status, request_id=None):
    return JsonResponse(error_body(status, request_id), status=status)
