# Generated for the My Profile / User Management feature.
#
# Adds User.avatar (ImageField), the same pattern already used by
# apps.core.models.Organization.logo. Nullable/blank so every existing
# account in the database is unaffected — no backfill needed, the
# frontend already falls back to initials when a user has no avatar.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        (
            "accounts",
            "0009_rename_login_histo_user_id_5f8b3d_idx_login_histo_user_id_dc65a1_idx_and_more",
        ),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="avatar",
            field=models.ImageField(blank=True, null=True, upload_to="user_avatars/"),
        ),
    ]
