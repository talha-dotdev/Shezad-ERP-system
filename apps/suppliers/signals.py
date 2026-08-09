from django.db.models import Sum, F, FloatField, Count, Avg, Min, Max, Case, When, Value as DjangoValue
from django.db.models.functions import Coalesce
from django.dispatch import receiver
from django.db.models.signals import post_save, post_delete, m2m_changed
from django.utils import timezone
from datetime import timedelta

from apps.suppliers.models import Supplier, SupplierDocument


@receiver(post_save, sender=Supplier)
@receiver(post_delete, sender=Supplier)
def update_supplier_analytics_on_change(sender, instance, **kwargs):
    """
    Recalculate supplier analytics whenever a Supplier is saved or deleted.
    
    Note: In a full implementation, this would listen to Purchase and Payment
    model signals to update the supplier's current_balance and analytics.
    For now, this ensures the denormalized fields stay consistent.
    
    Drift Prevention Strategy:
    1. All balance updates happen in atomic transactions (in Purchases/Payments app)
    2. This signal acts as a safety net for any missed updates
    3. A management command will periodically recalculate all balances from ledger
       to catch any drift that might occur over time
    """
    # This is a placeholder - actual analytics will be updated when
    # Purchases and Payments modules are implemented
    pass


@receiver(post_save, sender=SupplierDocument)
def notify_expiring_documents(sender, instance, created, **kwargs):
    """
    Send notification when a document is uploaded with an expiry date within 30 days.
    
    Future Enhancement: Integrate with notifications app to send alerts.
    """
    if not instance.expiry_date:
        return
    
    days_until_expiry = (instance.expiry_date - timezone.now().date()).days
    
    if 0 <= days_until_expiry <= 30:
        # TODO: Integrate with notifications app
        # Notification.objects.create(
        #     recipient=instance.supplier.organization.admin_users,
        #     title=f"Document Expiring: {instance.get_document_type_display()}",
        #     message=f"{instance.supplier.company_name}'s {instance.get_document_type_display()} expires in {days_until_expiry} days.",
        #     type='document_expiry',
        #     related_object=instance
        # )
        pass
