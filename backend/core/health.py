"""Bounded, real infrastructure probes. Never infer worker health from broker health."""

import asyncio
import logging
import time

from asgiref.sync import async_to_sync
from celery.exceptions import CeleryError
from celery.exceptions import TimeoutError as CeleryTimeoutError
from channels.layers import get_channel_layer
from django.conf import settings
from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.utils import DatabaseError
from django.utils.timezone import now
from kombu.exceptions import KombuError
from redis import Redis
from redis.exceptions import RedisError

from .tasks import infrastructure_probe

logger = logging.getLogger(__name__)


def result(status, message, started):
    return {
        "status": status,
        "message": message,
        "duration_ms": round((time.monotonic() - started) * 1000, 1),
    }


def failure(service, exc):
    logger.warning(
        "health_probe_failed", extra={"service": service, "error_type": type(exc).__name__}
    )


def database_probe():
    started = time.monotonic()
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            assert cursor.fetchone()[0] == 1
        return result("healthy", "Database query succeeded.", started)
    except (DatabaseError, AssertionError) as exc:
        failure("database", exc)
        return result(
            "unhealthy",
            "Database connection failed. Check database logs and configuration.",
            started,
        )


def migrations_probe():
    started = time.monotonic()
    try:
        executor = MigrationExecutor(connections["default"])
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            return result("unhealthy", "Unapplied migrations. Run the migration service.", started)
        return result("healthy", "All database migrations are applied.", started)
    except DatabaseError as exc:
        failure("migrations", exc)
        return result("unhealthy", "Could not inspect database migrations.", started)


def redis_probe():
    started = time.monotonic()
    try:
        with Redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1
        ) as client:
            if not client.ping():
                return result("unhealthy", "Redis did not acknowledge PING.", started)
        return result("healthy", "Redis acknowledged PING.", started)
    except (RedisError, OSError, ValueError) as exc:
        failure("redis", exc)
        return result(
            "unhealthy", "Redis connection failed. Check Redis logs and configuration.", started
        )


def worker_probe():
    started = time.monotonic()
    try:
        task = infrastructure_probe.apply_async(expires=5, retry=False)
        payload = task.get(timeout=settings.HEALTH_WORKER_TIMEOUT)
        task.forget()
        if payload != {"worker": "ok", "phase": 1}:
            return result("unhealthy", "Worker returned an unexpected diagnostic result.", started)
        return result(
            "healthy", "Celery test task completed through the broker and result backend.", started
        )
    except (CeleryTimeoutError, CeleryError, KombuError, RedisError, OSError, ValueError) as exc:
        failure("worker", exc)
        return result(
            "unhealthy", "Celery test task failed or timed out. Check the worker service.", started
        )


async def channel_round_trip():
    layer = get_channel_layer()
    channel = await layer.new_channel()
    try:
        await layer.send(channel, {"type": "health.probe"})
        received = await asyncio.wait_for(layer.receive(channel), timeout=1)
        if received != {"type": "health.probe"}:
            raise ValueError("Unexpected diagnostic message")
    finally:
        if hasattr(layer, "close_pools"):
            await layer.close_pools()


def channels_probe():
    started = time.monotonic()
    try:
        async_to_sync(asyncio.wait_for)(channel_round_trip(), timeout=2)
        return result(
            "healthy", "Channels message sent and received through the configured layer.", started
        )
    except (TimeoutError, RedisError, OSError, ValueError) as exc:
        failure("channels", exc)
        return result(
            "unhealthy", "Channels transport failed. Check its Redis configuration.", started
        )


def service_snapshot():
    checks = {
        "backend": {"status": "healthy", "message": "Django API responded.", "duration_ms": 0}
    }
    checks["database"] = database_probe()
    checks["migrations"] = (
        migrations_probe()
        if checks["database"]["status"] == "healthy"
        else {
            "status": "unknown",
            "message": "Not checked because the database is unavailable.",
            "duration_ms": 0,
        }
    )
    checks["redis"] = redis_probe()
    checks["channels"] = channels_probe()
    checks["worker"] = (
        worker_probe()
        if checks["redis"]["status"] == "healthy"
        else {
            "status": "unknown",
            "message": "Not checked because the broker is unavailable.",
            "duration_ms": 0,
        }
    )
    healthy = all(check["status"] == "healthy" for check in checks.values())
    return {
        "status": "healthy" if healthy else "degraded",
        "checked_at": now().isoformat(),
        "phase": 1,
        "signed_language": "bfi",
        "services": checks,
    }
