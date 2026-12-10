import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(bind=True, name="core.infrastructure_probe")
def infrastructure_probe(self):
    """Harmless worker smoke test, deliberately accepts no lecture content."""
    logger.info("infrastructure_probe_completed", extra={"task_id": self.request.id})
    return {"worker": "ok", "phase": 1}
