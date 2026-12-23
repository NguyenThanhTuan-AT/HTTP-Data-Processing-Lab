from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings


def stored_community_visibility():
    path = Path(settings.LAB_COMMUNITY_VISIBILITY_FILE)
    try:
        return path.read_text(encoding='utf-8').strip() == '1'
    except FileNotFoundError:
        return False


def community_visible():
    override = settings.LAB_SHOW_COMMUNITY_XSS
    return stored_community_visibility() if override is None else override


def set_community_visibility(visible):
    path = Path(settings.LAB_COMMUNITY_VISIBILITY_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as temporary:
        temp_path = Path(temporary.name)
        temporary.write('1\n' if visible else '0\n')
    try:
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)
