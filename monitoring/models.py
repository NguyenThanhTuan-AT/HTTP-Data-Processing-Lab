from django.db import models


class HttpLog(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    method = models.CharField(max_length=16)
    route = models.CharField(max_length=200)
    status_code = models.PositiveSmallIntegerField()
    duration_ms = models.FloatField()
