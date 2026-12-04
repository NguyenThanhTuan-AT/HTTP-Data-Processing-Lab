from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import HttpLog
from .services import DEFAULT_MAX_LOG_ROWS, DEFAULT_RETENTION_DAYS, get_monitoring_stats, prune_old_logs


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
    queryset = HttpLog.objects.order_by('-id')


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
