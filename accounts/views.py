from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from .models import User
from .serializers import RegistrationSerializer, UserSerializer


class UsersView(generics.ListCreateAPIView):
    queryset = User.objects.order_by('id')

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'POST' else [IsAdminUser()]

    def get_serializer_class(self):
        return RegistrationSerializer if self.request.method == 'POST' else UserSerializer


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class DeleteUserView(generics.GenericAPIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.is_staff or user.is_superuser:
            raise PermissionDenied('Không được xóa tài khoản quản trị qua API này.')
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
