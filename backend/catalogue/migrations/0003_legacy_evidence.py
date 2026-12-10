from django.db import migrations


def enrich_existing(apps, schema_editor):
    Permission = apps.get_model("catalogue", "LicencePermission")
    for row in Permission.objects.select_related("licence"):
        licence = row.licence
        row.evidence_text = row.rationale
        row.asset_scope = f"{licence.name} ({licence.scope})"
        row.conditions = licence.conditions or "No permission beyond the recorded decision"
        row.attribution_requirements = licence.attribution
        row.verified_at = licence.reviewed_at
        row.reviewer = "Migrated documentation audit; no new permission granted"
        row.save()


class Migration(migrations.Migration):
    dependencies = [("catalogue", "0002_dataset_provider_licencepermission_asset_scope_and_more")]
    operations = [migrations.RunPython(enrich_existing, migrations.RunPython.noop)]
