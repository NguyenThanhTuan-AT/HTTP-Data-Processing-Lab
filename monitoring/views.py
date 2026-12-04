from django.db.models import Avg, Count
from rest_framework import generics, serializers
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import HttpLog


class HttpLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HttpLog
        fields = ['id', 'created_at', 'method', 'route', 'status_code', 'duration_ms']


class LogsView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = HttpLogSerializer
    queryset = HttpLog.objects.order_by('-id')


class StatsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        logs = HttpLog.objects.all()
        return Response({
            'count': logs.count(),
            'average_duration_ms': logs.aggregate(value=Avg('duration_ms'))['value'] or 0,
            'by_method': list(logs.values('method').annotate(count=Count('id')).order_by('method')),
            'by_status': list(logs.values('status_code').annotate(count=Count('id')).order_by('status_code')),
        })
