from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response


@api_view(['GET'])
@permission_classes([IsAdminUser])
def lab_status(request):
    return Response({'status': 'not_implemented', 'detail': 'Security Lab đang chờ TV3 triển khai bằng dữ liệu giả lập.'}, status=501)
