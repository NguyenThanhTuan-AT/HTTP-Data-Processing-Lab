from django.core.management.base import BaseCommand
from monitoring.services import DEFAULT_MAX_LOG_ROWS, DEFAULT_RETENTION_DAYS, prune_old_logs


class Command(BaseCommand):
    help = 'Prune old HTTP metadata logs according to retention limits.'

    def add_arguments(self, parser):
        parser.add_argument('--max-rows', type=int, default=DEFAULT_MAX_LOG_ROWS)
        parser.add_argument('--days', type=int, default=DEFAULT_RETENTION_DAYS)

    def handle(self, *args, **options):
        deleted = prune_old_logs(max_rows=options['max_rows'], max_age_days=options['days'])
        self.stdout.write(self.style.SUCCESS(f'Deleted {deleted} old HttpLog record(s).'))
