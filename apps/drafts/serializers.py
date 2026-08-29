from rest_framework import serializers

from .models import Draft


class DraftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Draft
        fields = ["id", "module", "form_type", "record_id", "title", "data", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_data(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Draft data must be a JSON object.")
        # Problem 4, "DRAFT STORAGE" — never persist OTPs/passwords/
        # tokens/secrets even if a form's frontend code accidentally
        # included one; see Draft.sanitize_data for the exact rule.
        return Draft.sanitize_data(value)
