from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Adds optional address/phone/email fields to Organization so printed
    and exported Reports/statements can show a real company letterhead
    (module brief's Reports polish request, Sections 1/3/7: "SHEZAD
    ENTERPRISE / [Company Address] / [contact info] if available").
    All three are blank=True with no default data invented — a report's
    header simply omits a line that isn't filled in rather than showing
    a placeholder, so this is purely additive and changes nothing for
    existing rows or any other module.
    """

    dependencies = [
        ("core", "0002_backfill_main_warehouse"),
    ]

    operations = [
        migrations.AddField(
            model_name="organization",
            name="address",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="organization",
            name="phone",
            field=models.CharField(blank=True, max_length=30),
        ),
        migrations.AddField(
            model_name="organization",
            name="email",
            field=models.EmailField(blank=True, max_length=254),
        ),
    ]
