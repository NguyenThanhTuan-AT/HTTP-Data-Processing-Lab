from authentication.browser import page_access
from django.conf import settings
from django.contrib import admin
from pathlib import Path
from django.shortcuts import render
from django.views.static import serve


def home(request):
    return render(request, 'home.html', {'active_nav': 'home'})


@page_access(guest=True)
def register_page(request):
    return render(request, 'webui/register.html', {'active_nav': 'register'})


@page_access(guest=True)
def login_page(request):
    return render(request, 'webui/login.html', {'active_nav': 'login'})


@page_access(staff=False)
def profile_page(request):
    return render(request, 'webui/profile.html', {'active_nav': 'profile'})


@page_access(staff=True)
def users_page(request):
    return render(request, 'webui/users.html', {'active_nav': 'users'})


@page_access(staff=False)
def inspector_page(request):
    return render(request, 'webui/inspector.html', {'active_nav': 'inspector'})


@page_access(staff=True)
def dashboard_page(request):
    return render(request, 'webui/dashboard.html', {'active_nav': 'dashboard'})


@page_access(staff=True)
def security_lab_page(request):
    return render(request, 'webui/security_lab.html', {'active_nav': 'security_lab'})


def settings_page(request):
    return render(request, 'webui/settings.html', {'active_nav': 'settings'})


def static_asset(request, path):
    """Serve local static assets when running manage.py runserver with DEBUG=False."""
    if path.startswith('admin/'):
        # Only expose Django's bundled public assets, never its Python/templates.
        root = Path(admin.__file__).resolve().parent / 'static' / 'admin'
        return serve(request, path.removeprefix('admin/'), document_root=root)
    return serve(request, path, document_root=settings.BASE_DIR / 'static')
