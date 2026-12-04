from datetime import timedelta
from django.db.models import Avg, Count
from django.utils import timezone
from .models import HttpLog

DEFAULT_MAX_LOG_ROWS = 5000
DEFAULT_RETENTION_DAYS = 30


def get_monitoring_stats():
    logs = HttpLog.objects.all()
    return {
        'count': logs.count(),
        'average_duration_ms': logs.aggregate(value=Avg('duration_ms'))['value'] or 0,
        'by_method': list(logs.values('method').annotate(count=Count('id')).order_by('method')),
        'by_status': list(logs.values('status_code').annotate(count=Count('id')).order_by('status_code')),
    }


def prune_old_logs(max_rows=DEFAULT_MAX_LOG_ROWS, max_age_days=DEFAULT_RETENTION_DAYS):
    deleted_total = 0
    if max_age_days is not None and max_age_days >= 0:
        cutoff = timezone.now() - timedelta(days=max_age_days)
        deleted_age, _ = HttpLog.objects.filter(created_at__lt=cutoff).delete()
        deleted_total += deleted_age

    if max_rows is not None and max_rows >= 0:
        if max_rows == 0:
            deleted_excess, _ = HttpLog.objects.all().delete()
            deleted_total += deleted_excess
        else:
            threshold_id = (
                HttpLog.objects.order_by('-id')
                .values_list('id', flat=True)[max_rows - 1 : max_rows]
                .first()
            )
            if threshold_id is not None:
                deleted_excess, _ = HttpLog.objects.filter(id__lt=threshold_id).delete()
                deleted_total += deleted_excess

    return deleted_total
