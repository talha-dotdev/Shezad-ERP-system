from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Settings module — Company Profile (Phase 1). Adds an optional company
    logo to Organization so it can be used on Reports/PDF/Excel letterheads
    and printed receipts/statements (see apps.reports.exporters), the same
    way apps/core/migrations/0003_organization_letterhead_fields.py added
    address/phone/email. blank=True, null=True — purely additive, no
    default data invented, existing rows are unaffected.
    """

    dependencies = [
        ("core", "0003_organization_letterhead_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="organization",
            name="logo",
            field=models.ImageField(blank=True, null=True, upload_to="organization_logos/"),
        ),
    ]
