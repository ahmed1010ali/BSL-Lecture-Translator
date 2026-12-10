"""Run inside the backend container after `docker compose up --build -d`.

No mocks: checks HTTP, Postgres/pgvector, Redis, a real Celery worker and Channels Redis.
"""

import asyncio
import json
import os
import urllib.request

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from channels.layers import get_channel_layer  # noqa: E402
from core.tasks import infrastructure_probe  # noqa: E402
from django.db import connection  # noqa: E402
from django.db.migrations.executor import MigrationExecutor  # noqa: E402


async def channel_probe():
    layer = get_channel_layer()
    channel = await layer.new_channel()
    await layer.send(channel, {"type": "probe", "phase": 1})
    received = await asyncio.wait_for(layer.receive(channel), timeout=5)
    assert received == {"type": "probe", "phase": 1}
    await layer.close_pools()


def main():
    for path in ("health/live/", "health/ready/", "health/services/", "system/"):
        with urllib.request.urlopen(f"http://127.0.0.1:8000/api/{path}", timeout=10) as response:
            payload = json.load(response)
            assert response.status == 200
            if path == "system/":
                assert payload["signed_language"] == "bfi"
                assert payload["translation_available"] is False
            if path == "health/services/":
                assert payload["status"] == "healthy"
                assert all(check["status"] == "healthy" for check in payload["services"].values())
            print(f"PASS HTTP {path}")
    with connection.cursor() as cursor:
        cursor.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        row = cursor.fetchone()
        assert row, "pgvector extension has not been migrated"
        print(f"PASS Postgres / pgvector {row[0]}")
    executor = MigrationExecutor(connection)
    assert not executor.migration_plan(executor.loader.graph.leaf_nodes())
    print("PASS all database migrations applied")
    result = infrastructure_probe.delay()
    assert result.get(timeout=30) == {"worker": "ok", "phase": 1}
    print("PASS Celery broker -> worker -> result backend")
    asyncio.run(channel_probe())
    print("PASS Channels Redis round trip")
    with urllib.request.urlopen("http://127.0.0.1:8000/api/openapi.json", timeout=5) as response:
        assert json.load(response)["openapi"] == "3.1.0"
    print("PASS local OpenAPI documentation")


if __name__ == "__main__":
    main()
