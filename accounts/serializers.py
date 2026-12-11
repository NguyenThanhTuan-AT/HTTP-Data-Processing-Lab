from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'fullname', 'avatar', 'cover_image', 'is_staff', 'is_superuser', 'is_active']
        read_only_fields = ['id', 'username', 'is_staff', 'is_superuser', 'is_active']


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'fullname', 'password']
        read_only_fields = ['id']

    def validate(self, attrs):
        validate_password(attrs['password'], User(**{k: v for k, v in attrs.items() if k != 'password'}))
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
