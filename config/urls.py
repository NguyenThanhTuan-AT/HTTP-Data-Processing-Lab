from authentication import admin_access
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('api/practice/', include('security_lab.practice_urls')),
    path('admin/', admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/', include('authentication.urls')),
    path('api/monitoring/', include('monitoring.urls')),
    path('lab/', include('security_lab.urls')),
    path('', include('webui.urls')),
]
