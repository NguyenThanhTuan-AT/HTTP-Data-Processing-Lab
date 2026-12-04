from django.urls import path
from .views import LogsView, StatsView
urlpatterns = [path('logs/', LogsView.as_view()), path('stats/', StatsView.as_view())]
