# Bảo vệ và đo lường
from time import perf_counter
from django.http import JsonResponse
from .models import Event


class LocalOnly:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Peer address is checked directly; forwarded headers are never trusted.
        if request.META.get('REMOTE_ADDR') not in ('127.0.0.1', '::1'):
            return JsonResponse({'detail': 'Localhost only.'}, status=403)
        origin = request.headers.get('Origin')
        if origin and origin != 'http://' + request.get_host():
            return JsonResponse({'detail': 'Same origin required.'}, status=403)
        site = request.headers.get('Sec-Fetch-Site')
        if site and site not in ('same-origin', 'none'):
            return JsonResponse({'detail': 'Same origin required.'}, status=403)
        if request.method not in ('GET', 'HEAD', 'OPTIONS'):
            # Custom header prevents cross-site form submissions even on localhost.
            if request.headers.get('X-Lab-Request') != 'research':
                return JsonResponse({'detail': 'X-Lab-Request: research required.'}, status=403)
        response = self.get_response(request)
        response['X-Content-Type-Options'] = 'nosniff'
        response.setdefault('Cache-Control', 'no-store')
        if not request.path.startswith('/api/research/xss/render/'):
            response['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'"
            response['X-Frame-Options'] = 'SAMEORIGIN'
        return response


class Measurement:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = perf_counter()
        response = self.get_response(request)
        elapsed = round((perf_counter() - started) * 1000, 3)
        if request.path.startswith('/api/research/'):
            size = len(response.content)
            response['X-Lab-Server-Ms'] = str(elapsed)
            response['X-Lab-Body-Bytes'] = str(size)
            # No query strings, headers, credentials or bodies in persistent logs.
            if not request.path.startswith('/api/research/events/'):
                Event.objects.create(method=request.method, path=request.path[:100],
                                     status=response.status_code, latency_ms=elapsed, size_bytes=size)
                cutoff = Event.objects.order_by('-id').values_list('id', flat=True)[499:500]
                if cutoff:
                    Event.objects.filter(id__lt=cutoff[0]).delete()
        return response

