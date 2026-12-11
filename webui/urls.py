from django.urls import path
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
