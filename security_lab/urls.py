from django.urls import path
from .views import LabEntriesView, lab_render, lab_reset, lab_status

urlpatterns = [
    path('', lab_status, name='lab_status'),
    path('entries/', LabEntriesView.as_view(), name='lab_entries'),
    path('reset/', lab_reset, name='lab_reset'),
    path('render/', lab_render, name='lab_render'),
]
