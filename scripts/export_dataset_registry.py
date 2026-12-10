"""Read-only export of public provider provenance and permission evidence from PostgreSQL."""

import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from catalogue.media import database_audit  # noqa: E402
from catalogue.models import Dataset, Licence  # noqa: E402
from catalogue.views import licence_payload  # noqa: E402
from django.core.serializers.json import DjangoJSONEncoder  # noqa: E402

datasets, permissions = [], []
for dataset in Dataset.objects.exclude(provider="custom").order_by("slug"):
    datasets.append(
        {
            "slug": dataset.slug,
            "provider": dataset.provider,
            "version": dataset.version,
            "source_url": dataset.source_url,
            "metadata_url": dataset.metadata_url,
            "source_sha256": dataset.source_sha256,
            "normalized_sha256": dataset.normalized_sha256,
            "imported_at": dataset.imported_at,
            "provenance": dataset.provenance,
            "statistics": database_audit(dataset),
        }
    )
    licences = [dataset.metadata_licence, dataset.media_licence]
    licences.extend(
        Licence.objects.filter(
            pk__in=dataset.motions.values_list("licence_id", flat=True).distinct()
        )
    )
    for licence in licences:
        payload = licence_payload(licence)
        for usage, row in payload["permissions"].items():
            permissions.append(
                {
                    "dataset": dataset.slug,
                    "licence": licence.key,
                    "scope": licence.scope,
                    "usage": usage,
                    **row,
                }
            )
print(json.dumps({"datasets": datasets, "permissions": permissions}, cls=DjangoJSONEncoder))
