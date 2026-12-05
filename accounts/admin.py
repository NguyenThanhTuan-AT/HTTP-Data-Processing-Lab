from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from .models import User

admin.site.site_header = 'HTTP Data Processing Lab'
admin.site.site_title = 'Quản trị HTTP Lab'
admin.site.index_title = 'Quản trị hệ thống'
admin.site.empty_value_display = '—'

@admin.register(User)
class LabUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'fullname', 'is_active', 'is_staff', 'is_superuser', 'last_login')
    search_fields = ('username', 'email', 'fullname', 'first_name', 'last_name')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'groups')
    list_per_page = 25
    fieldsets = UserAdmin.fieldsets + (('Hồ sơ Lab', {'fields': ('fullname', 'avatar', 'cover_image')}),)

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if obj is not None and request.user.is_authenticated and obj.pk == request.user.pk:
            for field in ('is_active', 'is_staff', 'is_superuser'):
                if field not in readonly:
                    readonly.append(field)
        return tuple(readonly)

    def save_model(self, request, obj, form, change):
        if change and request.user.is_authenticated and obj.pk == request.user.pk:
            if not (obj.is_active and obj.is_staff and obj.is_superuser):
                raise PermissionDenied('Không được tự khóa hoặc hạ quyền chính tài khoản của mình.')
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        if obj is not None and request.user.is_authenticated and obj.pk == request.user.pk:
            return False
        return super().has_delete_permission(request, obj)

    def delete_model(self, request, obj):
        if request.user.is_authenticated and obj.pk == request.user.pk:
            raise PermissionDenied('Không được tự xóa chính tài khoản của mình.')
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        if request.user.is_authenticated and queryset.filter(pk=request.user.pk).exists():
            raise PermissionDenied('Không được tự xóa chính tài khoản của mình.')
        super().delete_queryset(request, queryset)


# JWT records contain live bearer credentials; keep them out of the admin UI.
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

for token_model in (BlacklistedToken, OutstandingToken):
    if admin.site.is_registered(token_model):
        admin.site.unregister(token_model)
