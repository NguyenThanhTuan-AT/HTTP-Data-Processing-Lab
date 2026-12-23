# Mô hình dữ liệu
from django.db import models
from django.conf import settings


class Item(models.Model):
    name = models.CharField(max_length=80)
    quantity = models.PositiveIntegerField()


class StoredDemo(models.Model):
    # Fixed synthetic payload only, never arbitrary user HTML.
    marker = models.CharField(max_length=20, default='synthetic')
    payload = models.TextField(default='')


class XssPayload(models.Model):
    method = models.CharField(max_length=6)
    source = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class XssItem(models.Model):
    # Deliberately separate from the main Item table.
    name = models.CharField(max_length=80)
    quantity = models.PositiveIntegerField()


class CommunityComment(models.Model):
    """Trusted, text-only comments, independent of archived HTML fixtures."""
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    source = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class IntegrityComment(models.Model):
    """One isolated copy per reader; never normal CRUD."""
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    source = models.TextField()
    original_source = models.TextField(default="")
    source_comment_id = models.PositiveBigIntegerField(null=True, blank=True)
    sample_comment_id = models.PositiveBigIntegerField(null=True, blank=True)
    replacement = models.CharField(max_length=120, default="")
    run = models.CharField(max_length=32, default="")
    armed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)


class CookieObservation(models.Model):
    """Bounded diagnostic result; no cookie values or authentication material."""
    sample = models.ForeignKey(CommunityComment, on_delete=models.CASCADE)
    reader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    http_visible = models.BooleanField()
    http_httponly = models.BooleanField()
    js_visible = models.BooleanField()
    js_httponly = models.BooleanField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['sample', 'reader'], name='unique_cookie_observation')]


class Event(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=100)
    status = models.IntegerField()
    latency_ms = models.FloatField()
    size_bytes = models.PositiveIntegerField()

