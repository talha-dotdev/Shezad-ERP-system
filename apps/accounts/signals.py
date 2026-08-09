from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.core.models import Organization as CoreOrganization

from .models import Role, User, UserRole
from .roles import seed_default_roles


@receiver(post_save, sender=CoreOrganization)
def seed_default_roles_for_new_organization(sender, instance, created, **kwargs):
    """
    Phase 6 — Role Based Security.

    The moment a new Organization is created, give it the six SRS
    Section 5 default roles (Owner, Manager, Cashier, Salesman,
    Accountant, Auditor) pre-wired with sensible permissions, so the very
    first user created for that org (see
    ensure_default_role_assignment below) always has something to be
    assigned to. Existing organizations were already backfilled by
    migration 0005_seed_default_roles — this signal only covers ones
    created afterward.
    """
    if created:
        seed_default_roles(instance)


@receiver(post_save, sender=User)
def ensure_default_role_assignment(sender, instance, created, **kwargs):
    """
    On first creation of a User, if their organization already has a
    "Cashier" default role (SRS Section 5) and the new user has no roles
    yet, assign it automatically so no account is left with zero
    permissions. This is a convenience default only — an Owner/Admin can
    reassign roles at any time via the Role/UserRole endpoints, and this
    signal never overrides an existing assignment.
    """

    if not created:
        return

    if UserRole.objects.filter(user=instance).exists():
        return

    default_role = Role.objects.filter(
        organization=instance.organization, name="Cashier"
    ).first()
    if default_role:
        UserRole.objects.create(user=instance, role=default_role)
