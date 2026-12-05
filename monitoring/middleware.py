import logging
from time import perf_counter
from .models import HttpLog
from .services import prune_old_logs

logger = logging.getLogger(__name__)
AUTO_PRUNE_INTERVAL = 200


class HttpLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        started = perf_counter()
        response = self.get_response(request)
        match = request.resolver_match
        if (request.path.startswith('/api/')
                and not request.path.startswith('/api/monitoring/')
                and request.path != '/api/browser-session/'):
            try:
                # Use route patterns only: no body, query, headers, IP, token or personal data.
                log = HttpLog.objects.create(
                    method=request.method[:16],
                    route=(match.route if match else '<unmatched>')[:200],
                    status_code=response.status_code,
                    duration_ms=max(0, (perf_counter() - started) * 1000),
                )
                if log.id % AUTO_PRUNE_INTERVAL == 0:
                    prune_old_logs()
            except Exception as exc:
                logger.warning('Failed to persist HTTP metadata log: %s', exc)
        return response
