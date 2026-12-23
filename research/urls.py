# Điều hướng request
from django.urls import path
from django.contrib.staticfiles.views import serve
from . import views, xss_lab, community, observations, community_xss

urlpatterns = [
    path('api/research/xss/community/session/', community.session),
    path('api/research/xss/community/logout/', community.sign_out),
    path('api/research/xss/community/comments/', community.comments),
    path('api/research/xss/community/comments/<int:pk>/', community.comments),
    path('api/research/xss/community/comments/<int:pk>/permissions/', community.permission_probe),
    path('api/research/xss/community/integrity/', community.integrity_target),
    path('api/research/xss/community/cookie-events/', community.cookie_events),
    path('api/research/xss/community/cookies/', community.test_cookies),
    path('api/research/xss/observations/cookies/', observations.cookies),
    path('api/research/xss/observations/cookies/page/', observations.cookie_page),
    path('api/research/xss/observations/session/', observations.session),
    path('api/research/xss/observations/session/<str:operation>/', observations.session_permission),
    path('api/research/xss/render/community/<int:pk>/', community_xss.render_community),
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
