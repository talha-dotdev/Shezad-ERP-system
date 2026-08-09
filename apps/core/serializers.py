from rest_framework import serializers

from .models import AuditLog, Organization, SystemSetting, Warehouse


class OrganizationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "business_type",
            "default_currency",
            "timezone",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = [
            "id",
            "organization",
            "name",
            "address",
            "is_main",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ["id", "organization", "key", "value", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    """
    Read-only by design — audit logs are never created or edited through the
    API directly; they are written by application logic as a side effect of
    other actions (see Database Architecture, Section 3.5 and Section 11).
    """

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "organization",
            "actor",
            "action_type",
            "entity_table",
            "entity_id",
            "before_value",
            "after_value",
            "reason",
            "ip_address",
            "created_at",
        ]
        read_only_fields = fields
