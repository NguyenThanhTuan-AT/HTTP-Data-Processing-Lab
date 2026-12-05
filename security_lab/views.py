from django.shortcuts import render
from authentication.browser import browser_user
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.views.decorators.clickjacking import xframe_options_sameorigin
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import LabEntry
from .serializers import LabEntrySerializer

SEED_ENTRIES = [
    {
        'author_alias': 'sv_demo_01',
        'content': 'Gói tin HTTP POST JSON hợp lệ — dữ liệu văn bản sạch.',
        'is_seed': True,
    },
    {
        'author_alias': 'sv_demo_02',
        'content': 'Kiểm tra mã hóa UTF-8 và ký tự đặc biệt: 100% an toàn khi escape.',
        'is_seed': True,
    },
]


def ensure_seed_entries():
    if not LabEntry.objects.exists():
        LabEntry.objects.bulk_create([LabEntry(**item) for item in SEED_ENTRIES])


def _is_local_request(request):
    forwarded_for = (request.META.get('HTTP_X_FORWARDED_FOR') or '').strip()
    if forwarded_for:
        return False
    remote_addr = (request.META.get('REMOTE_ADDR') or '').strip()
    host = request.get_host().split(':')[0].strip().lower()
    return remote_addr in {'127.0.0.1', '::1'} and host in {'127.0.0.1', 'localhost', 'testserver'}


@api_view(['GET'])
@permission_classes([IsAdminUser])
def lab_status(request):
    ensure_seed_entries()
    return Response({
        'status': 'ready',
        'safe_mode_default': True,
        'local_only_unsafe_preview': True,
        'entry_count': LabEntry.objects.count(),
        'endpoints': ['/lab/', '/lab/entries/', '/lab/reset/', '/lab/render/'],
    }, status=status.HTTP_200_OK)


class LabEntriesView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        ensure_seed_entries()
        serializer = LabEntrySerializer(LabEntry.objects.all(), many=True)
        return Response({'count': len(serializer.data), 'results': serializer.data}, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = LabEntrySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(is_seed=False)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def lab_reset(request):
    LabEntry.objects.all().delete()
    LabEntry.objects.bulk_create([LabEntry(**item) for item in SEED_ENTRIES])
    serializer = LabEntrySerializer(LabEntry.objects.all(), many=True)
    return Response({'status': 'reset', 'count': len(serializer.data), 'results': serializer.data}, status=status.HTTP_200_OK)


@xframe_options_sameorigin
def lab_render(request):
    """Render synthetic LabEntry records in patched (default) or local-only vulnerable mode."""
    user = browser_user(request) if not request.META.get('HTTP_AUTHORIZATION') else None
    if request.META.get('HTTP_AUTHORIZATION'):
        try:
            result = JWTAuthentication().authenticate(request)
            user = result[0] if result else None
        except (AuthenticationFailed, InvalidToken):
            user = None
    if not user or not user.is_active or not user.is_staff:
        from django.http import HttpResponseForbidden
        response = HttpResponseForbidden('Không có quyền truy cập.')
        response['Cache-Control'] = 'no-store'
        return response
    ensure_seed_entries()
    mode = request.GET.get('mode', 'safe').strip().lower()
    confirm = request.GET.get('confirm', '').strip().lower()
    theme = request.GET.get('theme', 'light').strip().lower()
    if theme not in {'light', 'dark'}:
        theme = 'light'
    entries = LabEntry.objects.all()

    if mode == 'unsafe':
        if confirm != 'local' or not _is_local_request(request):
            response = render(
                request,
                'security_lab/render_blocked.html',
                {'reason': 'Chế độ mô phỏng lỗ hổng chỉ được phép chạy cục bộ (127.0.0.1/localhost) khi có xác nhận tường minh.'},
                status=403,
            )
            response['Cache-Control'] = 'no-store'
            return response
        response = render(request, 'security_lab/render_unsafe.html', {'entries': entries, 'theme': theme})
        response['Content-Security-Policy'] = "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'"
        response['Cache-Control'] = 'no-store'
        response['X-XSS-Lab-Mode'] = 'vulnerable-local-only'
        return response

    response = render(request, 'security_lab/render_safe.html', {'entries': entries, 'theme': theme})
    response['Cache-Control'] = 'no-store'
    response['X-XSS-Lab-Mode'] = 'patched-escaped'
    response['Content-Security-Policy'] = "default-src 'self'; script-src 'none'; object-src 'none'"
    return response
