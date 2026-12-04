from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import LogoutView, ThrottledLoginView

urlpatterns = [
    path('login/', ThrottledLoginView.as_view()),
    path('token/refresh/', TokenRefreshView.as_view()),
    path('logout/', LogoutView.as_view()),
]
