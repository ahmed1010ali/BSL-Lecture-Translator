from unittest.mock import MagicMock, patch

from celery.exceptions import TimeoutError as CeleryTimeoutError
from core import health
from django.db.utils import OperationalError
from redis.exceptions import ConnectionError as RedisConnectionError


def good():
    return {"status": "healthy", "message": "Probe succeeded.", "duration_ms": 1}


def test_database_probe_executes_a_query_and_redacts_connection_errors():
    with patch("core.health.connections") as connections:
        cursor = connections.__getitem__.return_value.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = (1,)
        assert health.database_probe()["status"] == "healthy"
        cursor.execute.assert_called_once_with("SELECT 1")
        connections.__getitem__.return_value.cursor.side_effect = OperationalError(
            "secret-password"
        )
        result = health.database_probe()
        assert result["status"] == "unhealthy"
        assert "secret-password" not in str(result)


def test_migrations_pending_and_applied():
    with patch("core.health.MigrationExecutor") as executor:
        executor.return_value.migration_plan.return_value = []
        assert health.migrations_probe()["status"] == "healthy"
        executor.return_value.migration_plan.return_value = [object()]
        assert health.migrations_probe()["status"] == "unhealthy"
        executor.side_effect = OperationalError("sensitive database address")
        assert "sensitive" not in str(health.migrations_probe())


def test_redis_ping_success_and_failure():
    with patch("core.health.Redis.from_url") as factory:
        factory.return_value.__enter__.return_value.ping.return_value = True
        assert health.redis_probe()["status"] == "healthy"
        factory.side_effect = RedisConnectionError("redis://private:password@host")
        result = health.redis_probe()
        assert result["status"] == "unhealthy"
        assert "password" not in str(result)


def test_worker_requires_a_real_result_not_just_task_submission():
    with patch("core.health.infrastructure_probe.apply_async") as submit:
        submit.return_value.get.return_value = {"worker": "ok", "phase": 1}
        assert health.worker_probe()["status"] == "healthy"
        submit.assert_called_once_with(expires=5, retry=False)
        submit.return_value.get.assert_called_once_with(timeout=2)
        submit.return_value.forget.assert_called_once()
        submit.return_value.get.side_effect = CeleryTimeoutError("private failure detail")
        result = health.worker_probe()
        assert result["status"] == "unhealthy"
        assert "private" not in str(result)


def test_worker_rejects_an_unexpected_result():
    with patch("core.health.infrastructure_probe.apply_async") as submit:
        submit.return_value.get.return_value = {"worker": "wrong"}
        assert health.worker_probe()["status"] == "unhealthy"


def test_channels_success_and_transport_failure():
    # Uses the real test in-memory layer; integration smoke uses Redis separately.
    assert health.channels_probe()["status"] == "healthy"
    with patch("core.health.async_to_sync") as bridge:
        bridge.return_value.side_effect = RedisConnectionError("private-host")
        # Avoid constructing an unawaited coroutine when the async bridge itself is mocked.
        with patch("core.health.channel_round_trip", MagicMock(return_value=None)):
            result = health.channels_probe()
        assert result["status"] == "unhealthy"
        assert "private-host" not in str(result)


def test_services_endpoint_with_healthy_infrastructure(client):
    with (
        patch("core.health.database_probe", return_value=good()),
        patch("core.health.migrations_probe", return_value=good()),
        patch("core.health.redis_probe", return_value=good()),
        patch("core.health.channels_probe", return_value=good()),
        patch("core.health.worker_probe", return_value=good()),
    ):
        response = client.get("/api/health/services/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["signed_language"] == "bfi"
    assert response["Cache-Control"] == "no-store"


def test_failed_redis_is_not_mistaken_for_a_working_worker(client):
    with (
        patch("core.health.database_probe", return_value=good()),
        patch("core.health.migrations_probe", return_value=good()),
        patch("core.health.redis_probe", return_value={**good(), "status": "unhealthy"}),
        patch("core.health.channels_probe", return_value={**good(), "status": "unhealthy"}),
        patch("core.health.worker_probe") as worker,
    ):
        response = client.get("/api/health/services/")
    assert response.status_code == 503
    assert response.json()["services"]["backend"]["status"] == "healthy"
    assert response.json()["services"]["worker"]["status"] == "unknown"
    worker.assert_not_called()


def test_unavailable_database_leaves_migrations_unknown():
    with (
        patch("core.health.database_probe", return_value={**good(), "status": "unhealthy"}),
        patch("core.health.migrations_probe") as migrations,
        patch("core.health.redis_probe", return_value=good()),
        patch("core.health.channels_probe", return_value=good()),
        patch("core.health.worker_probe", return_value=good()),
    ):
        snapshot = health.service_snapshot()
    assert snapshot["services"]["migrations"]["status"] == "unknown"
    migrations.assert_not_called()
