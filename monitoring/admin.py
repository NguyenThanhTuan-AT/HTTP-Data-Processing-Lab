from django.contrib import admin
from .models import HttpLog


@admin.register(HttpLog)
class HttpLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'method', 'route', 'status_code', 'duration_ms')
    search_fields = ('route',)
    list_filter = ('method', 'status_code', 'created_at')
    date_hierarchy = 'created_at'
    ordering = ('-created_at', '-pk')
    list_per_page = 50
    fields = ('created_at', 'method', 'route', 'status_code', 'duration_ms')
    readonly_fields = fields
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
