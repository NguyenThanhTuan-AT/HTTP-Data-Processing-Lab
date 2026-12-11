from django.db import models


class LabEntry(models.Model):
    author_alias = models.CharField(max_length=60, default='guest_demo')
    content = models.TextField(max_length=1000)
    is_seed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'{self.author_alias}: {self.content[:40]}'


from .practice_models import PracticeData, PracticeEvent  # noqa: E402,F401
