from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

admin.site.site_header = 'HTTP Data Processing Lab'
admin.site.site_title = 'Quản trị HTTP Lab'
admin.site.index_title = 'Quản trị hệ thống'
admin.site.empty_value_display = '—'

@admin.register(User)
class LabUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'fullname', 'is_active', 'is_staff', 'last_login')
    search_fields = ('username', 'email', 'fullname', 'first_name', 'last_name')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'groups')
    list_per_page = 25
    fieldsets = UserAdmin.fieldsets + (('Hồ sơ Lab', {'fields': ('fullname', 'avatar', 'cover_image')}),)


# JWT records contain live bearer credentials; keep them out of the admin UI.
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

for token_model in (BlacklistedToken, OutstandingToken):
    if admin.site.is_registered(token_model):
        admin.site.unregister(token_model)
