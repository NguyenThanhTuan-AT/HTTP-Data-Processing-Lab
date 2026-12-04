from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True)
    fullname = models.CharField(max_length=100, blank=True)
    avatar = models.URLField(blank=True)
    cover_image = models.URLField(blank=True)
