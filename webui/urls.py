from django.urls import path
from .learning import guide_page, learning_page, security_monitor_page, request_logs_page
from .views import (
    dashboard_page,
    home,
    inspector_page,
    login_page,
    profile_page,
    register_page,
    security_lab_page,
    settings_page,
    static_asset,
    users_page,
)

urlpatterns = [
    path('playground/', learning_page, name='practice'),
    path('guide/', guide_page, name='guide'),
    path('monitoring/requests/', request_logs_page, name='request_logs'),
    path('monitoring/security/', security_monitor_page, name='security_monitor'),
    path('fuzzing/', learning_page, {'topic': 'fuzzing'}, name='fuzzing'),
    path('rate-limiting/', learning_page, {'topic': 'rate'}, name='rate'),
    path('xss/stored/', learning_page, {'topic': 'stored_xss'}, name='stored_xss'),
    path('xss/reflected/', learning_page, {'topic': 'reflected_xss'}, name='reflected_xss'),
    path('access-control/', learning_page, {'topic': 'access'}, name='access'),
    path('history/', learning_page, {'topic': 'history'}, name='history'),
    path('', home, name='home'),
    path('register/', register_page, name='register'),
    path('login/', login_page, name='login'),
    path('profile/', profile_page, name='profile'),
    path('users/', users_page, name='users'),
    path('inspector/', inspector_page, name='inspector'),
    path('dashboard/', dashboard_page, name='dashboard'),
    path('security-lab/', security_lab_page, name='security_lab'),
    path('settings/', settings_page, name='settings'),
    path('static/<path:path>', static_asset, name='webui_static'),
]
