from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from .models import User
from .serializers import RegistrationSerializer, UserSerializer


class UsersView(generics.ListCreateAPIView):
    def get_queryset(self):
        queryset = User.objects.order_by('id')
        search = (self.request.query_params.get('search') or '').strip()
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(fullname__icontains=search)
            )
        is_staff_param = (self.request.query_params.get('is_staff') or '').strip().lower()
        if is_staff_param in {'true', '1'}:
            queryset = queryset.filter(is_staff=True)
        elif is_staff_param in {'false', '0'}:
            queryset = queryset.filter(is_staff=False)
        return queryset

    def get_permissions(self):
        return [AllowAny()] if self.request.method == 'POST' else [IsAdminUser()]

    def get_serializer_class(self):
        return RegistrationSerializer if self.request.method == 'POST' else UserSerializer


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user

    @transaction.atomic
    def perform_update(self, serializer):
        from .policy import audit
        user = serializer.save()
        audit(user, user, 'profile.update', serializer.validated_data.keys())


class DeleteUserView(generics.GenericAPIView):
    permission_classes = [IsAdminUser]

    @transaction.atomic
    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.pk == request.user.pk:
            raise PermissionDenied('Không được tự xóa chính tài khoản của mình.')
        if user.is_staff or user.is_superuser:
            raise PermissionDenied('Không được xóa tài khoản quản trị qua API này.')
        from .policy import require_lower, audit
        require_lower(request.user, user)
        audit(request.user, user, 'api.delete')
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
