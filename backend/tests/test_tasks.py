import logging

from core.tasks import infrastructure_probe


def test_worker_probe_eager_execution(caplog):
    with caplog.at_level(logging.INFO, logger="core.tasks"):
        result = infrastructure_probe.delay()
    assert result.get() == {"worker": "ok", "phase": 1}
    record = next(record for record in caplog.records if record.name == "core.tasks")
    assert record.task_id == result.id
