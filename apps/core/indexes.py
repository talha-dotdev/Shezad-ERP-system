"""
Database indexes for performance optimization.

These indexes are defined separately from models to keep model files clean
and to make it easier to add/remove indexes based on deployment needs.

Add these indexes via migrations before going to production.
"""
from django.db import models


class OrganizationIndexMixin(models.Model):
    """
    Mixin to add common indexes for organization-scoped queries.
    
    Usage: Add to Meta.indexes in any model that inherits from 
    OrganizationScopedModel.
    
    Example:
        class Meta:
            indexes = [
                *OrganizationIndexMixin.Meta.indexes,
                # your other indexes
            ]
    """
    
    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=["organization"], name="idx_%(app_label)s_%(class)s_org"),
        ]


class SoftDeleteIndexMixin(models.Model):
    """
    Mixin to add index for soft-delete filtering.
    
    Usage: Add to Meta.indexes in any model that inherits from SoftDeleteModel.
    """
    
    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=["is_deleted"], name="idx_%(app_label)s_%(class)s_deleted"),
        ]


class TimestampIndexMixin(models.Model):
    """
    Mixin to add indexes for time-based queries.
    
    Usage: Add to Meta.indexes in any TimeStampedModel.
    """
    
    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=["created_at"], name="idx_%(app_label)s_%(class)s_created"),
            models.Index(fields=["updated_at"], name="idx_%(app_label)s_%(class)s_updated"),
        ]
