import uuid
from django.db import models


class BrowserIdentity(models.Model):
    """Server authority shared by app tabs and admin; version fences stale writes."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    secret = models.UUIDField(default=uuid.uuid4, editable=False)
    version = models.PositiveBigIntegerField(default=0)
    refresh = models.TextField(blank=True)
    auth_hash = models.CharField(max_length=128, blank=True)
    privileges = models.CharField(max_length=16, blank=True)
    admin_session = models.CharField(max_length=40, blank=True)

    user = models.ForeignKey('accounts.User', null=True, blank=True, on_delete=models.CASCADE)
    expires_at = models.DateTimeField(null=True, blank=True)
