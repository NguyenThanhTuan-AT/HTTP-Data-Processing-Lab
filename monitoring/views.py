import csv
from io import StringIO
from rest_framework.renderers import BaseRenderer, JSONRenderer
from django.http import HttpResponse
from rest_framework import generics, serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import HttpLog
from .services import DEFAULT_MAX_LOG_ROWS, DEFAULT_RETENTION_DAYS, get_monitoring_stats, prune_old_logs


def _sanitize_csv_cell(value):
    text = str(value)
    if text and text[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + text
    return text


def _filter_logs_queryset(request):
    queryset = HttpLog.objects.order_by('-id')
    method = (request.query_params.get('method') or '').strip().upper()
    if method:
        queryset = queryset.filter(method=method)

    status_raw = (request.query_params.get('status_code') or '').strip()
    if status_raw:
        try:
            status_code = int(status_raw)
        except ValueError as exc:
            raise ValidationError({'status_code': ['status_code phải là số nguyên hợp lệ.']}) from exc
        queryset = queryset.filter(status_code=status_code)

    route = (request.query_params.get('route') or '').strip()
    if route:
        queryset = queryset.filter(route__icontains=route)
    return queryset


class HttpLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HttpLog
        fields = ['id', 'created_at', 'method', 'route', 'status_code', 'duration_ms']


class PruneRequestSerializer(serializers.Serializer):
    max_rows = serializers.IntegerField(min_value=0, default=DEFAULT_MAX_LOG_ROWS)
    max_age_days = serializers.IntegerField(min_value=0, default=DEFAULT_RETENTION_DAYS)


class LogsView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = HttpLogSerializer

    def get_queryset(self):
        return _filter_logs_queryset(self.request)


class CsvErrorRenderer(BaseRenderer):
    """Negotiate CSV Accept headers; successful exports use HttpResponse below."""
    media_type = 'text/csv'
    format = 'csv'
    charset = 'utf-8'

    def render(self, data, accepted_media_type=None, renderer_context=None):
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(['field', 'detail'])
        for key, value in (data or {}).items():
            writer.writerow([_sanitize_csv_cell(key), _sanitize_csv_cell(value)])
        return output.getvalue()


class ExportLogsCsvView(APIView):
    renderer_classes = [JSONRenderer, CsvErrorRenderer]
    permission_classes = [IsAdminUser]

    def get(self, request):
        queryset = _filter_logs_queryset(request)[:5000]
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="http_logs.csv"'
        response.write('\ufeff')
        writer = csv.writer(response)
        writer.writerow(['id', 'created_at', 'method', 'route', 'status_code', 'duration_ms'])
        for row in queryset:
            writer.writerow([
                row.id,
                row.created_at.isoformat(),
                _sanitize_csv_cell(row.method),
                _sanitize_csv_cell(row.route),
                row.status_code,
                f'{row.duration_ms:.2f}',
            ])
        return response


class StatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(get_monitoring_stats())


class PruneLogsView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = PruneRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        deleted = prune_old_logs(
            max_rows=serializer.validated_data['max_rows'],
            max_age_days=serializer.validated_data['max_age_days'],
        )
        return Response(
            {'deleted': deleted, 'remaining': HttpLog.objects.count()},
            status=status.HTTP_200_OK,
        )
