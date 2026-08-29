# Signal handlers for the `core` app.
#
# Every OrganizationScopedModel that needs stock tracking (Inventory's
# Stock model) requires a Warehouse to attach to, and there was
# previously no automatic way for an Organization to end up with one —
# this left new organizations with zero warehouses and no in-app way to
# create one, which in turn meant Inventory's "add opening stock" flow
# had nothing to attach a Stock row to. Auto-creating exactly one
# "Main Warehouse" (is_main=True) per Organization closes that gap
# without requiring any manual setup step.
#
# Organizations that already existed before this signal was activated
# are backfilled once via apps/core/migrations/0002_backfill_main_warehouse.py
# rather than by this signal (which only fires on new Organization rows).

from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender="core.Organization")
def create_default_main_warehouse(sender, instance, created, **kwargs):
    if not created:
        return
    from .models import Warehouse

    if not Warehouse.objects.filter(organization=instance, is_main=True).exists():
        Warehouse.objects.create(
            organization=instance, name="Main Warehouse", is_main=True
        )
