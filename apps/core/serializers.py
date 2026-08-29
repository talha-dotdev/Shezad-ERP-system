from rest_framework import serializers

from .branding import resolve_logo_url
from .models import AuditLog, Organization, SystemSetting, Warehouse


class OrganizationSerializer(serializers.ModelSerializer):
    """
    Settings module — Company Profile. Extended (Phase 1) to expose
    address/phone/email/logo, which previously existed on the model
    (address/phone/email since 0003_organization_letterhead_fields) but
    were never serialized, so there was no way to edit them through the
    API. `logo` is write-via-multipart (ImageField); `logo_url` is the
    read-only absolute-ish URL other consumers (Reports letterhead,
    receipts) can point an <img>/PDF Image at.
    """

    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "business_type",
            "default_currency",
            "timezone",
            "address",
            "phone",
            "email",
            "logo",
            "logo_url",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {"logo": {"write_only": True, "required": False}}

    def get_logo_url(self, obj):
        return resolve_logo_url(obj, self.context.get("request"))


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

    # Integration phase (Dashboard "Recent Activity" — module brief
    # Section 15/26): the raw `actor` FK id isn't enough to render "Ali
    # confirmed Sale #..." in a feed, and the frontend has no other way
    # to resolve a user id to a name for this endpoint. Purely additive
    # read-only field — doesn't change what `actor` returns for any
    # existing consumer.
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "organization",
            "actor",
            "actor_name",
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

    def get_actor_name(self, obj):
        actor = obj.actor
        if actor is None:
            return "System"
        return getattr(actor, "full_name", "") or getattr(actor, "phone", "") or str(actor)
