# Mã nguồn ứng dụng
import logging
from urllib.parse import urlsplit


class RedactRequestLine(logging.Filter):
    """Django runserver also logs requests; omit query values there too."""
    def filter(self, record):
        if isinstance(record.args, tuple) and record.args and isinstance(record.args[0], str):
            line = record.args[0].split(' ')
            if len(line) == 3 and line[0] in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'):
                line[1] = urlsplit(line[1]).path
                record.args = (' '.join(line),) + record.args[1:]
        return True
