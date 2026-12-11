from django.conf import settings
from django.db import models


class PracticeData(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=80)
    quantity = models.PositiveSmallIntegerField(default=0)


class PracticeEvent(models.Model):
    """Fixed metadata only: never persist submitted body, query or headers."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    kind = models.CharField(max_length=16)
    method = models.CharField(max_length=8)
    target = models.CharField(max_length=64)
    status_code = models.PositiveSmallIntegerField()
    duration_ms = models.FloatField()
    passed = models.BooleanField(null=True)
