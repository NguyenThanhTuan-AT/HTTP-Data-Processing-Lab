from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView


class ThrottledLoginView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True, allow_blank=False)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            if str(token['user_id']) != str(request.user.pk):
                return Response({'detail': 'Token owner mismatch.'}, status=403)
            token.blacklist()
            from .browser import revoke_token_sessions
            revoke_token_sessions(serializer.validated_data['refresh'])
        except TokenError:
            return Response(
                {'detail': 'Refresh token không hợp lệ hoặc đã bị thu hồi.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {'detail': 'Đăng xuất thành công; refresh token đã bị thu hồi.'},
            status=status.HTTP_200_OK,
        )
