"""Real PostgreSQL + HTTP verification; no source motion/video/model payload requests."""

import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from catalogue.models import Dataset, Decision, MotionAsset, Usage  # noqa: E402
from catalogue.motion_provider import SignVerseProvider  # noqa: E402
from catalogue.signverse import seed_signverse_licences  # noqa: E402
from django.conf import settings  # noqa: E402
from django.core.exceptions import PermissionDenied  # noqa: E402

dataset = Dataset.objects.get(slug="signverse-bfi-audit")
assert dataset.motions.count() == 1026
assert set(dataset.motions.values_list("signed_language", flat=True)) == {"bfi"}
assert not dataset.motions.exclude(verification="metadata_only").exists()
assert not dataset.entries.exists() and not dataset.motions.exclude(local_path="").exists()
licences = seed_signverse_licences()
provider = SignVerseProvider()
provider.import_metadata(
    Path(settings.DATASET_STORAGE_ROOT) / "signverse/bfi-metadata.json",
    metadata_licence=licences["metadata"],
    media_licence=licences["media"],
    motion_licence=licences["motion"],
)
assert MotionAsset.objects.filter(dataset=dataset).count() == 1026
assert licences["motion"].permissions.get(usage=Usage.COMMERCIAL).decision == Decision.PROHIBITED
blocked = 0
for asset in dataset.motions.filter(is_pilot=True):
    for usage in (
        Usage.DOWNLOAD,
        Usage.STORAGE,
        Usage.TRAINING,
        Usage.VISUALISATION,
        Usage.RECONSTRUCTION,
        Usage.RETARGET,
        Usage.AVATAR_DISTRIBUTION,
    ):
        try:
            provider.validate_permission(asset, usage)
        except PermissionDenied:
            blocked += 1
        else:
            raise AssertionError("Uncleared human motion became usable")
assert blocked == 21
print("PASS real PostgreSQL: 1,026 bfi-only references; idempotent reimport; 0 motion files")
print("PASS three metadata pilot references: all 21 attempted use gates denied")
with urlopen("http://127.0.0.1:8000/api/motion/synthetic/", timeout=10) as response:
    payload = json.load(response)
document = payload["document"]
assert document["kind"] == "synthetic_test" and document["signed_language"] == "und"
assert document["is_bsl_translation"] is False and len(document["frames"]) == 48
assert sum(len(x["names"]) for x in document["channels"].values()) == 128
assert payload["quality"]["missing"] == 6
try:
    urlopen("http://127.0.0.1:8000/api/motion/assets/", timeout=10)
    raise AssertionError("Unauthenticated private motion catalogue was exposed")
except HTTPError as error:
    assert error.code == 403
print(
    "PASS real HTTP: synthetic 48-frame/128-point fixture, 6 missing points; private catalogue 403"
)
