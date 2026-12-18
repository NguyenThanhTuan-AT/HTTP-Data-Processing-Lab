# Mô hình dữ liệu
from django.db import models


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


class Event(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=100)
    status = models.IntegerField()
    latency_ms = models.FloatField()
    size_bytes = models.PositiveIntegerField()

