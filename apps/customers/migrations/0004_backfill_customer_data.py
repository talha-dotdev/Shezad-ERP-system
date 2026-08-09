from django.db import migrations


CUSTOMER_CODE_PREFIX = "CUST-"


def backfill(apps, schema_editor):
    """
    For any Customer rows that already existed before this sprint's field
    additions (migration 0003):

      1. Assign each one a real, unique customer_code — "CUST-0001",
         "CUST-0002", ... numbered per organization, ordered by
         created_at so the oldest customer gets the lowest number.
      2. Best-effort carry the old `tax_number` value forward into the
         new `cnic` field, so splitting one field into CNIC/NTN doesn't
         silently lose data. `tax_number` was documented as "CNIC or NTN,
         if applicable" with no way to tell which any given row is, so
         this is a reasonable default landing spot, not a guaranteed
         correct classification — flagged in the rollout notes so any
         row that was actually an NTN can be corrected by hand.

    Written against the historical model (via apps.get_model), so it
    doesn't depend on — or break if — Customer.save()'s code-generation
    logic changes later.
    """
    Customer = apps.get_model("customers", "customer")

    organization_ids = (
        Customer.objects.order_by().values_list("organization_id", flat=True).distinct()
    )
    for organization_id in organization_ids:
        rows = Customer.objects.filter(organization_id=organization_id).order_by("created_at")
        for index, row in enumerate(rows, start=1):
            update_fields = []
            if not row.customer_code:
                row.customer_code = f"{CUSTOMER_CODE_PREFIX}{index:04d}"
                update_fields.append("customer_code")
            if getattr(row, "tax_number", "") and not row.cnic:
                row.cnic = row.tax_number
                update_fields.append("cnic")
            if update_fields:
                row.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    # Data backfill isn't meaningfully reversible (we can't know which
    # customer_code/cnic values were auto-assigned by this migration vs.
    # entered later) — reversing 0003's AddField operations is enough to
    # undo the schema change; this migration has nothing further to undo.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0003_customer_add_fields"),
    ]

    operations = [
        migrations.RunPython(backfill, noop_reverse),
    ]
