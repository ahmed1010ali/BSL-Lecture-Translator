import json
import logging

from core.logging import JsonFormatter
from django.test import override_settings
from django.urls import path, resolve
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny


@api_view(["GET"])
@permission_classes([AllowAny])
def failing_view(request):
    raise RuntimeError("private-database-password")


urlpatterns = [path("api/test/failure/", failing_view)]


def test_api_errors_and_request_ids_are_consistent(client):
    response = client.get("/api/does-not-exist/?token=do-not-log")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_404"
    assert response.json()["error"]["request_id"] == response["X-Request-ID"]
    assert "do-not-log" not in response.content.decode()
    response = client.post("/api/system/", {})
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "http_405"


@override_settings(ROOT_URLCONF=__name__)
def test_unhandled_api_exception_returns_safe_json(client):
    response = client.get("/api/test/failure/")
    assert response.status_code == 500
    assert response.json()["error"]["message"] == "An internal error occurred."
    assert "private-database-password" not in response.content.decode()
    assert "Traceback" not in response.content.decode()


def test_structured_request_logging_does_not_log_query_or_unmatched_path(client, caplog):
    with caplog.at_level(logging.INFO, logger="core.middleware"):
        response = client.get("/api/private-identifier/?token=never-log-this")
    record = next(record for record in caplog.records if record.name == "core.middleware")
    payload = json.loads(JsonFormatter().format(record))
    assert payload["event"] == "http_request"
    assert payload["status_code"] == 404
    assert payload["request_id"] == response["X-Request-ID"]
    assert payload["route"] == "unmatched"
    assert "never-log-this" not in json.dumps(payload)
    assert "private-identifier" not in json.dumps(payload)


def test_framework_log_strings_and_exceptions_are_not_exposed():
    record = logging.LogRecord(
        "celery.worker", logging.ERROR, "", 1, "redis://user:password@private-host", (), None
    )
    payload = json.loads(JsonFormatter().format(record))
    assert payload["event"] == "framework_event"
    assert "password" not in json.dumps(payload)


def test_local_docs_and_openapi_match_routed_endpoints(client):
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"] == "3.1.0"
    assert len(schema["paths"]) == 39
    assert "/api/studio/lectures/{lecture_id}/signing-tracks/" in schema["paths"]
    assert "/api/studio/capture/" in schema["paths"]
    assert "503" in schema["paths"]["/api/health/services/"]["get"]["responses"]
    for route in schema["paths"]:
        value = (
            "00000000-0000-0000-0000-000000000001"
            if "/studio/" in route and "/avatars/" not in route
            else "1"
        )
        assert resolve(
            route.replace("{pk}", value).replace("{kind}", "video").replace("{lecture_id}", value)
        ).func
    page = client.get("/api/docs/")
    assert page.status_code == 200
    assert b"OpenAPI 3.1" in page.content
    assert b"https://" not in page.content  # No external scripts or asset dependency.
    assert client.post("/api/openapi.json").status_code == 405
