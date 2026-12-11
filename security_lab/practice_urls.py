from django.urls import path
from .practice import (DataView, RateView, StaffProbe, ExecuteView, SuiteView,
                       ValidationView, HistoryView, PracticeMonitoringView, XSSView)

urlpatterns = [
    path('data/', DataView.as_view()),
    path('rate/', RateView.as_view()),
    path('staff-probe/', StaffProbe.as_view()),
    path('validate/', ValidationView.as_view()),
    path('execute/', ExecuteView.as_view()),
    path('suite/', SuiteView.as_view()),
    path('history/', HistoryView.as_view()),
    path('monitoring/', PracticeMonitoringView.as_view()),
    path('xss/', XSSView.as_view()),
]
