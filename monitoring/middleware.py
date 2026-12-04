from time import perf_counter
from .models import HttpLog


class HttpLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = perf_counter()
        response = self.get_response(request)
        match = request.resolver_match
        if request.path.startswith('/api/') and not request.path.startswith('/api/monitoring/'):
            # Use route patterns only: no body, query, headers, IP, token or personal data.
            HttpLog.objects.create(
                method=request.method[:16], route=(match.route if match else '<unmatched>')[:200],
                status_code=response.status_code,
                duration_ms=max(0, (perf_counter() - started) * 1000),
            )
        return response
