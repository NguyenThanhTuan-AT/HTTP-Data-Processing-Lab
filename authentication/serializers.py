from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import InvalidToken
from accounts.models import User
from rest_framework_simplejwt.tokens import RefreshToken

class ActiveTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = RefreshToken(attrs['refresh'])
        if not User.objects.filter(pk=token['user_id'], is_active=True).exists():
            raise InvalidToken('Account unavailable.')
        return super().validate(attrs)
