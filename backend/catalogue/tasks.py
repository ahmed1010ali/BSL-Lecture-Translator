from pathlib import Path

from celery import shared_task
from django.conf import settings

from .bsldict import import_bsldict, select_pilot


@shared_task(name="catalogue.import_metadata", soft_time_limit=300, time_limit=360)
def import_metadata(relative_path="bsldict/metadata.json"):
    root = Path(settings.DATASET_STORAGE_ROOT).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or path.suffix != ".json":
        raise ValueError("Only inert JSON under private dataset storage may be imported")
    dataset = import_bsldict(path)
    pilot = select_pilot(dataset, limit=100)
    return {"dataset": dataset.slug, "records": dataset.import_cursor, "pilot_labels": pilot}
