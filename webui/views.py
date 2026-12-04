from django.conf import settings
from django.shortcuts import render
from django.views.static import serve


def home(request):
    return render(request, 'home.html', {'active_nav': 'home'})


def register_page(request):
    return render(request, 'webui/register.html', {'active_nav': 'register'})


def login_page(request):
    return render(request, 'webui/login.html', {'active_nav': 'login'})


def profile_page(request):
    return render(request, 'webui/profile.html', {'active_nav': 'profile'})


def users_page(request):
    return render(request, 'webui/users.html', {'active_nav': 'users'})


def inspector_page(request):
    return render(request, 'webui/inspector.html', {'active_nav': 'inspector'})


def dashboard_page(request):
    return render(request, 'webui/dashboard.html', {'active_nav': 'dashboard'})


def security_lab_page(request):
    return render(request, 'webui/security_lab.html', {'active_nav': 'security_lab'})


def settings_page(request):
    return render(request, 'webui/settings.html', {'active_nav': 'settings'})


def static_asset(request, path):
    """Serve local static assets when running manage.py runserver with DEBUG=False."""
    return serve(request, path, document_root=settings.BASE_DIR / 'static')
