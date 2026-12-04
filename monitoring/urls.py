from django.urls import path
from .views import ExportLogsCsvView, LogsView, PruneLogsView, StatsView

urlpatterns = [
    path('logs/', LogsView.as_view()),
    path('logs/export/', ExportLogsCsvView.as_view()),
    path('stats/', StatsView.as_view()),
    path('prune/', PruneLogsView.as_view()),
]
