from django.contrib import admin
from .models import LabEntry


@admin.register(LabEntry)
class LabEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'author_alias', 'is_seed', 'created_at')
    search_fields = ('author_alias',)
    list_filter = ('is_seed', 'created_at')
    readonly_fields = ('created_at',)
    fields = ('author_alias', 'content', 'is_seed', 'created_at')
    list_per_page = 25
    ordering = ('-created_at', '-pk')
