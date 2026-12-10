from unittest.mock import MagicMock, patch

import pytest
from django.db.utils import OperationalError
from redis.exceptions import ConnectionError as RedisConnectionError


def test_liveness_never_requires_database(client):
    with patch("core.views.connections") as database:
        response = client.get("/api/health/live/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    database.__getitem__.assert_not_called()


def test_status_is_explicitly_bsl_and_not_translation(client):
    response = client.get("/api/system/")
    assert response.status_code == 200
    assert response.json()["signed_language"] == "bfi"
    assert response.json()["translation_available"] is False
    assert response.json()["review_required"] is True


@pytest.mark.parametrize("url", ["/api/system/", "/api/health/live/", "/api/health/ready/"])
def test_diagnostics_are_read_only(client, url):
    assert client.post(url, {}).status_code == 405


def test_readiness_success(client):
    database = MagicMock()
    cursor = database.__getitem__.return_value.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (1,)
    with patch("core.views.connections", database), patch("core.views.Redis.from_url") as redis:
        redis.return_value.__enter__.return_value.ping.return_value = True
        response = client.get("/api/health/ready/")
    assert response.status_code == 200
    assert response.json()["checks"] == {"database": True, "redis": True}


def test_readiness_redacts_failure_details(client):
    database = MagicMock()
    database.__getitem__.return_value.cursor.side_effect = OperationalError("secret-db-password")
    with patch("core.views.connections", database), patch("core.views.Redis.from_url") as redis:
        redis.side_effect = RedisConnectionError("private-host-name")
        response = client.get("/api/health/ready/")
    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "checks": {"database": False, "redis": False},
    }
    assert b"secret" not in response.content
    assert b"private-host" not in response.content


def test_no_upload_or_translation_endpoint(client):
    assert client.post("/api/lectures/", {}).status_code == 404
    assert client.post("/api/translate/", {}).status_code == 404
