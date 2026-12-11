import os
from pathlib import Path
from django.conf import settings
from django.db import transaction
from accounts.policy import audit
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


def load_dotenv_fallback(env_path: Path):
    """Read simple KEY=VALUE lines from local .env without overriding existing os.environ."""
    if not env_path.exists():
        return {}
    values = {}
    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


class Command(BaseCommand):
    help = 'Create or verify local admin account using environment variables or local .env (never hardcoded).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--if-configured',
            action='store_true',
            help='Exit silently with success when LOCAL_ADMIN_* variables are not configured.',
        )
        parser.add_argument(
            '--sync-password',
            action='store_true',
            help='Update password and admin flags if the user already exists.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        dotenv_values = load_dotenv_fallback(Path(settings.BASE_DIR) / '.env')
        username = (os.environ.get('LOCAL_ADMIN_USERNAME') or dotenv_values.get('LOCAL_ADMIN_USERNAME', '')).strip()
        email = (os.environ.get('LOCAL_ADMIN_EMAIL') or dotenv_values.get('LOCAL_ADMIN_EMAIL', '')).strip()
        password = os.environ.get('LOCAL_ADMIN_PASSWORD') or dotenv_values.get('LOCAL_ADMIN_PASSWORD', '')

        if not username or not email or not password:
            msg = 'Bo qua tao admin tu dong: chua cau hinh LOCAL_ADMIN_USERNAME / LOCAL_ADMIN_EMAIL / LOCAL_ADMIN_PASSWORD trong moi truong hoac .env.'
            if options['if_configured']:
                self.stdout.write(msg)
                return
            self.stderr.write(self.style.WARNING(msg))
            return

        User = get_user_model()
        existing = User.objects.filter(username=username).first()
        if existing is not None:
            if options['sync_password']:
                existing.email = email
                existing.is_staff = True
                existing.is_superuser = True
                existing.is_active = True
                existing.set_password(password)
                existing.save()
                audit(None, existing, 'local_admin.sync', ('email', 'password', 'is_staff', 'is_superuser', 'is_active'))
                self.stdout.write(self.style.SUCCESS(f'Da dong bo quyen va mat khau cho tai khoan admin "{username}".'))
            else:
                self.stdout.write(self.style.SUCCESS(f'Tai khoan admin "{username}" da ton tai trong database.'))
            return

        created = User.objects.create_superuser(username=username, email=email, password=password)
        audit(None, created, 'local_admin.create')
        self.stdout.write(self.style.SUCCESS(f'Da tao tai khoan admin cuc bo "{username}".'))
