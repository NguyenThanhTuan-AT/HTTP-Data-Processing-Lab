from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'fullname', 'avatar', 'cover_image', 'is_staff', 'is_superuser', 'is_active', 'is_owner']
        read_only_fields = ['id', 'username', 'is_staff', 'is_superuser', 'is_active', 'is_owner']


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'fullname', 'password']
        read_only_fields = ['id']

    def validate(self, attrs):
        validate_password(attrs['password'], User(**{k: v for k, v in attrs.items() if k != 'password'}))
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        from .policy import audit
        user = User.objects.create_user(**validated_data)
        audit(None, user, 'account.register')
        return user
