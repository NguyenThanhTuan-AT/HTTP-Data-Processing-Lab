from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import LogoutView, ThrottledLoginView

from .browser import browser_session
from .serializers import ActiveTokenRefreshSerializer

urlpatterns = [
    path('browser-session/', browser_session),
    path('login/', ThrottledLoginView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view(serializer_class=ActiveTokenRefreshSerializer)),
    path('logout/', LogoutView.as_view()),
]
