# Điều hướng request
from django.urls import path
from django.contrib.staticfiles.views import serve
from . import views, xss_lab

urlpatterns = [
    path('', views.home),
    path('assets/<path:path>', serve, {'insecure': True}),
    path('api/research/items/', views.Items.as_view()),
    path('api/research/headers/validate/', views.ValidateHeaders.as_view()),
    path('api/research/items/<int:pk>/', views.Items.as_view()),
    path('api/research/dataset/', views.Dataset.as_view()),
    path('api/research/probe/', views.Probe.as_view()),
    path('api/research/rate/', views.Rate.as_view()),
    path('api/research/xss/store/', views.StoreXSS.as_view()),
    path('api/research/xss/render/', views.render_xss),
    path('api/research/xss/payloads/', xss_lab.Payloads.as_view()),
    path('api/research/xss/render/<int:pk>/', xss_lab.render_payload),
    path('api/research/xss/data/', xss_lab.XssData.as_view()),
    path('api/research/xss/data/reset/', xss_lab.ResetXssData.as_view()),
    path('api/research/events/', views.Events.as_view()),
]
