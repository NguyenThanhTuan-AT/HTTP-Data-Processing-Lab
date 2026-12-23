# Bảo vệ và đo lường
import gzip
import io
import zlib
from time import perf_counter
from django.conf import settings
from django.http import JsonResponse
from .models import Event

DEFAULT_GZIP_MAX_DECOMPRESSED_BYTES = 16384
GZIP_STREAM_CHUNK_BYTES = 4096


class _BoundedCompressedStream:
    """Read compressed request bytes from WSGI stream in chunks with a hard ceiling."""

    def __init__(self, stream, max_compressed_bytes):
        self._stream = stream
        self._limit = max_compressed_bytes
        self.total_read = 0

    def read(self, size=-1):
        step = GZIP_STREAM_CHUNK_BYTES if size is None or size < 0 else min(size, GZIP_STREAM_CHUNK_BYTES)
        data = self._stream.read(step)
        if data:
            self.total_read += len(data)
            if self.total_read > self._limit:
                raise OverflowError('Compressed payload exceeds limit.')
        return data


def _is_json_content_type(content_type):
    normalized = (content_type or '').strip().lower()
    return normalized == 'application/json' or normalized.endswith('+json')


def _is_gzip_encoding(content_encoding):
    encodings = [part.strip().lower() for part in (content_encoding or '').split(',') if part.strip()]
    return len(encodings) == 1 and encodings[0] in ('gzip', 'x-gzip')


class GzipJsonRequestMiddleware:
    """Stream-decompress Content-Encoding: gzip on JSON requests in 4 KB chunks with a strict upper bound."""

    def __init__(self, get_response):
        self.get_response = get_response

    def _max_bytes(self):
        configured = getattr(settings, 'GZIP_JSON_MAX_DECOMPRESSED_BYTES', None)
        if configured is not None:
            return int(configured)
        upload_limit = getattr(settings, 'DATA_UPLOAD_MAX_MEMORY_SIZE', None)
        if upload_limit is not None:
            return int(upload_limit)
        return DEFAULT_GZIP_MAX_DECOMPRESSED_BYTES

    def _open_request_stream(self, request, max_compressed_bytes):
        if not getattr(request, '_read_started', False) and hasattr(request, '_stream') and request._stream is not None:
            request._read_started = True
            return _BoundedCompressedStream(request._stream, max_compressed_bytes)
        raw_body = request.body
        if len(raw_body) > max_compressed_bytes:
            raise OverflowError('Compressed payload exceeds limit.')
        return _BoundedCompressedStream(io.BytesIO(raw_body), max_compressed_bytes)

    def _decompress_safely(self, compressed_stream, max_bytes):
        chunks = []
        total = 0
        # Always read at least one small chunk so empty gzip streams still validate headers/CRC.
        first = compressed_stream.read(GZIP_STREAM_CHUNK_BYTES)
        if not first:
            return None
        chained = io.BytesIO(first)

        class _ChainedReader:
            def read(self, size=-1):
                part = chained.read(size)
                if part:
                    return part
                return compressed_stream.read(size)

        with gzip.GzipFile(fileobj=_ChainedReader(), mode='rb') as gz:
            while True:
                read_len = min(GZIP_STREAM_CHUNK_BYTES, max_bytes - total + 1)
                chunk = gz.read(read_len)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise OverflowError('Decompressed payload exceeds limit.')
                chunks.append(chunk)
        return b''.join(chunks)

    def __call__(self, request):
        content_encoding = request.META.get('HTTP_CONTENT_ENCODING', '')
        decompressed_size = None
        if _is_gzip_encoding(content_encoding) and _is_json_content_type(request.content_type):
            max_bytes = self._max_bytes()
            # GZip header+trailer adds >=18 bytes even on tiny uncompressible inputs.
            max_compressed_bytes = max_bytes + 1024
            try:
                stream = self._open_request_stream(request, max_compressed_bytes)
                decompressed = self._decompress_safely(stream, max_bytes)
            except OverflowError:
                return JsonResponse(
                    {'detail': 'Kích thước dữ liệu JSON sau khi giải nén gzip vượt quá giới hạn cho phép.'},
                    status=413,
                )
            except (gzip.BadGzipFile, EOFError, OSError, zlib.error):
                return JsonResponse({'detail': 'Dữ liệu nén gzip không hợp lệ.'}, status=400)
            if decompressed is not None:
                decompressed_size = len(decompressed)
                request._body = decompressed
                request._stream = io.BytesIO(decompressed)
                request._read_started = False
                request.META['CONTENT_LENGTH'] = str(decompressed_size)
                request.META.pop('HTTP_CONTENT_LENGTH', None)
                request.META.pop('HTTP_CONTENT_ENCODING', None)
                request.__dict__.pop('headers', None)
        response = self.get_response(request)
        if decompressed_size is not None:
            response['X-Lab-Request-Decompressed'] = str(decompressed_size)
        return response


class LocalOnly:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Peer address is checked directly; forwarded headers are never trusted.
        if request.META.get('REMOTE_ADDR') not in ('127.0.0.1', '::1'):
            return JsonResponse({'detail': 'Localhost only.'}, status=403)
        origin = request.headers.get('Origin')
        if origin and origin != request.scheme + '://' + request.get_host():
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

