from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import InvalidToken
from accounts.models import User
from rest_framework_simplejwt.tokens import RefreshToken

class ActiveTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = RefreshToken(attrs['refresh'])
        user_id = token.get('user_id')
        if not user_id or not User.objects.filter(pk=user_id, is_active=True).exists():
            raise InvalidToken('Account unavailable.')
        return super().validate(attrs)
