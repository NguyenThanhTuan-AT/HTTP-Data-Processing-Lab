from django.urls import path
from .views import UsersView, ProfileView, DeleteUserView
urlpatterns = [
    path('user/', UsersView.as_view()),
    path('user/<int:pk>/', DeleteUserView.as_view()),
    path('update-profile/', ProfileView.as_view()),
]
