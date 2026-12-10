"""Run in the backend container after importing the real pinned BSLDict release."""

import json
import os
from io import StringIO
from pathlib import Path
from urllib.request import urlopen

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()

from catalogue.bsldict import SOURCE_SHA256, import_bsldict  # noqa: E402
from catalogue.models import Dataset, Decision, MediaAsset, SignEntry, SignVariant  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.management import call_command  # noqa: E402


def main():
    dataset = Dataset.objects.get(slug="bsldict-v1")
    assert dataset.source_sha256 == SOURCE_SHA256 and dataset.import_complete
    assert dataset.entries.count() == 9283
    assert SignVariant.objects.filter(entry__dataset=dataset).count() == 14122
    assert MediaAsset.objects.filter(variant__entry__dataset=dataset).count() == 14122
    print("PASS real PostgreSQL catalogue: 9,283 labels / 14,122 exemplars")
    before = (SignEntry.objects.count(), SignVariant.objects.count(), MediaAsset.objects.count())
    import_bsldict(Path(settings.DATASET_STORAGE_ROOT) / "bsldict/metadata.json")
    assert before == (
        SignEntry.objects.count(),
        SignVariant.objects.count(),
        MediaAsset.objects.count(),
    )
    print("PASS idempotent real-data reimport: no duplicate rows")
    assert dataset.entries.filter(is_pilot=True).count() == 100
    assert set(dataset.media_licence.permissions.values_list("decision", flat=True)) == {
        Decision.UNKNOWN
    }
    output = StringIO()
    call_command("download_pilot", limit=100, stdout=output)
    assert json.loads(output.getvalue()) == {"verified": 0, "blocked": 100, "failed": 0}
    assert not list(Path(settings.MEDIA_ASSET_ROOT).glob("*.mp4"))
    print("PASS 100 metadata pilot entries; all 100 original-media downloads blocked by rights")
    with urlopen("http://127.0.0.1:8000/api/catalogue/datasets/", timeout=10) as response:
        item = next(row for row in json.load(response)["datasets"] if row["slug"] == dataset.slug)
    assert item["statistics"]["vocabulary_labels"] == 9283
    assert item["statistics"]["verified_media_files"] == 0
    assert "local_path" not in json.dumps(item)
    print("PASS dataset API returns measured database data without binary files or private paths")


if __name__ == "__main__":
    main()
