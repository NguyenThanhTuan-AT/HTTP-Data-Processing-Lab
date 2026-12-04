from django.urls import path
from .views import lab_status
urlpatterns = [path('', lab_status)]
