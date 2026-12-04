from django.utils.html import escape
from rest_framework import serializers
from .models import LabEntry


class LabEntrySerializer(serializers.ModelSerializer):
    escaped_content = serializers.SerializerMethodField()
    has_html_markup = serializers.SerializerMethodField()

    class Meta:
        model = LabEntry
        fields = ['id', 'author_alias', 'content', 'escaped_content', 'has_html_markup', 'is_seed', 'created_at']
        read_only_fields = ['id', 'escaped_content', 'has_html_markup', 'is_seed', 'created_at']

    def validate_author_alias(self, value):
        cleaned = value.strip()
        return cleaned or 'attacker_sim'

    def validate_content(self, value):
        if not value or not value.strip():
            raise serializers.ValidationError('Nội dung giả lập không được để trống.')
        return value

    def get_escaped_content(self, obj):
        return escape(obj.content)

    def get_has_html_markup(self, obj):
        lower = obj.content.lower()
        return '<' in lower and '>' in lower
