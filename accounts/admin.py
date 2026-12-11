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
    list_display_links = None
    list_display = ('account_link', 'email', 'fullname', 'role', 'is_active', 'is_staff', 'is_superuser', 'last_login')
    search_fields = ('username', 'email', 'fullname', 'first_name', 'last_name')
    list_filter = ('is_active', 'is_staff', 'is_superuser', 'groups')
    list_per_page = 25
    fieldsets = UserAdmin.fieldsets + (('Hồ sơ Lab', {'fields': ('fullname', 'avatar', 'cover_image', 'is_owner')}),)

    def get_queryset(self, request):
        from django.db.models import Value
        from .policy import current_actor, rank
        actor = current_actor(request)
        return super().get_queryset(request).annotate(_actor_rank=Value(rank(actor)), _actor_pk=Value(actor.pk))

    @admin.display(description='Username', ordering='username')
    def account_link(self, obj):
        from django.utils.html import format_html
        from django.urls import reverse
        from .policy import rank
        if obj.pk == obj._actor_pk or obj._actor_rank > rank(obj):
            return format_html('<a href="{}">{}</a>', reverse('admin:accounts_user_change', args=[obj.pk]), obj.username)
        return obj.username

    def action_checkbox(self, obj):
        from django.utils.html import format_html
        from .policy import rank
        if obj.pk == obj._actor_pk or obj._actor_rank <= rank(obj):
            return format_html('<input type="checkbox" disabled aria-label="{}">', 'Protected account')
        return super().action_checkbox(obj)

    @admin.display(description='Vai trò')
    def role(self, obj):
        return 'System Owner' if obj.is_owner else 'Super Admin' if obj.is_superuser else 'Admin' if obj.is_staff else 'User'

    def _safe_log(self, request, obj, flag):
        from django.contrib.admin.models import LogEntry
        from django.contrib.contenttypes.models import ContentType
        return LogEntry.objects.log_action(user_id=request.user.pk,
            content_type_id=ContentType.objects.get_for_model(obj).pk,
            object_id=obj.pk, object_repr=f'Account #{obj.pk}',
            action_flag=flag, change_message='Account administration; see SecurityAudit for changed field names.')

    def log_addition(self, request, obj, message):
        return self._safe_log(request, obj, 1)

    def log_change(self, request, obj, message):
        return self._safe_log(request, obj, 2)

    def log_deletions(self, request, queryset):
        return [self._safe_log(request, obj, 3) for obj in queryset]

    def get_readonly_fields(self, request, obj=None):
        readonly = ['is_owner', 'groups', 'user_permissions']
        if obj and obj.pk == request.user.pk:
            readonly += ['is_active', 'is_staff', 'is_superuser']
        elif not request.user.is_owner:
            readonly += ['is_superuser']
        return tuple(readonly)

    def has_add_permission(self, request):
        from .policy import current_actor
        current_actor(request)
        return True

    def has_change_permission(self, request, obj=None):
        from .policy import current_actor, rank
        actor = current_actor(request)
        return obj is None or obj.pk == actor.pk or rank(actor) > rank(obj)

    def has_view_permission(self, request, obj=None):
        return self.has_change_permission(request, obj)

    def save_model(self, request, obj, form, change):
        from .policy import current_actor, validate_assignment, audit
        actor = current_actor(request)
        old = User.objects.select_for_update().get(pk=obj.pk) if change else None
        if any(f in request.POST for f in ('groups', 'user_permissions', 'is_owner')):
            raise PermissionDenied('Indirect permissions and Owner cannot be changed through web.')
        for field in ('is_active', 'is_staff', 'is_superuser'):
            if field in self.get_readonly_fields(request, old) and field in request.POST:
                if (request.POST[field] in ('on', '1', 'true')) != getattr(old or obj, field):
                    raise PermissionDenied('Forbidden privilege assignment.')
        validate_assignment(actor, old, obj)
        super().save_model(request, obj, form, change)
        audit(actor, obj, 'admin.update' if change else 'admin.create', getattr(form, 'changed_data', ()))

    def user_change_password(self, request, id, form_url=''):
        from .policy import current_actor, require_lower, audit
        actor = current_actor(request)
        from django.contrib.admin.utils import unquote
        from django.http import Http404
        target = self.get_object(request, unquote(id))
        if target is None:
            raise Http404
        if target.pk != actor.pk:
            require_lower(actor, target)
        response = super().user_change_password(request, id, form_url)
        if request.method == 'POST' and response.status_code == 302:
            audit(actor, target, 'admin.password')
        return response

    def has_delete_permission(self, request, obj=None):
        from .policy import current_actor, rank
        actor = current_actor(request)
        return obj is None or (obj.pk != actor.pk and rank(actor) > rank(obj))

    def delete_model(self, request, obj):
        from .policy import current_actor, require_lower, audit
        actor = current_actor(request)
        require_lower(actor, User.objects.get(pk=obj.pk))
        audit(actor, obj, 'admin.delete')
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        from .policy import current_actor, require_lower, audit
        from django.db import transaction
        with transaction.atomic():
            actor = current_actor(request)
            targets = list(queryset.select_for_update())
            for target in targets:
                require_lower(actor, target)
            for target in targets:
                audit(actor, target, 'admin.bulk_delete')
            super().delete_queryset(request, queryset)


from django.contrib.auth.models import Group, Permission
from django.contrib.sessions.models import Session
from django.contrib.admin.models import LogEntry
from .models import SecurityAudit

for model in (Group, Permission, Session, LogEntry):
    if admin.site.is_registered(model):
        admin.site.unregister(model)

@admin.register(SecurityAudit)
class SecurityAuditAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'actor_id_value', 'target_id_value', 'action', 'fields')
    readonly_fields = list_display
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# JWT records contain live bearer credentials; keep them out of the admin UI.
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

for token_model in (BlacklistedToken, OutstandingToken):
    if admin.site.is_registered(token_model):
        admin.site.unregister(token_model)
