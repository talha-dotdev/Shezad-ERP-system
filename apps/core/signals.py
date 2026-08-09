# Signal handlers for the `core` app.
#
# No core-specific signals are required yet. This file exists (and is
# imported from CoreConfig.ready()) so that future cross-cutting signals —
# e.g. auto-creating a default `Warehouse` when a new `Organization` is
# created, or invalidating cached dashboard aggregates when a
# `SystemSetting` changes — have a designated home without needing a new
# app.py wiring change later.
#
# Example (left commented out intentionally — activate when needed):
#
# from django.db.models.signals import post_save
# from django.dispatch import receiver
#
# from .models import Organization, Warehouse
#
#
# @receiver(post_save, sender=Organization)
# def create_default_main_warehouse(sender, instance, created, **kwargs):
#     if created and not instance.warehouse_set.filter(is_main=True).exists():
#         Warehouse.objects.create(
#             organization=instance, name="Main Warehouse", is_main=True
#         )
