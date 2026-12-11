from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True)
    fullname = models.CharField(max_length=100, blank=True)
    avatar = models.URLField(blank=True)
    cover_image = models.URLField(blank=True)

    is_owner = models.BooleanField(default=False, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['is_owner'], condition=models.Q(is_owner=True), name='singleton_system_owner'),
            models.CheckConstraint(condition=models.Q(is_owner=False) | models.Q(is_active=True, is_staff=True, is_superuser=True), name='owner_required_flags'),
        ]


class SecurityAudit(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    actor_id_value = models.BigIntegerField(null=True)
    target_id_value = models.BigIntegerField(null=True)
    action = models.CharField(max_length=64)
    # Only fixed field names, never values, credentials, usernames or request bodies.
    fields = models.CharField(max_length=256, blank=True)
