from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from research.models import CommunityComment, CookieObservation, IntegrityComment, Event, Item, StoredDemo, XssItem, XssPayload
from research.xss_lab import SEED


class Command(BaseCommand):
    help = (
        'Bảo trì Lab: logs all | logs <số ngày> | '
        'crud clear | crud reset | crud id | xss reset | community reset. Thêm --yes để bỏ qua xác nhận.'
    )

    def add_arguments(self, parser):
        parser.add_argument('target', choices=('logs', 'crud', 'xss', 'community'))
        parser.add_argument('action')
        parser.add_argument('--yes', action='store_true', help='Xác nhận xóa hoặc đặt lại.')

    def confirm(self, message, yes):
        self.stdout.write(message)
        if yes:
            return True
        try:
            confirmed = input('Nhập YES để xác nhận: ').strip() == 'YES'
        except (EOFError, KeyboardInterrupt):
            confirmed = False
        if not confirmed:
            self.stdout.write('Đã hủy; không thay đổi dữ liệu.')
        return confirmed

    def handle(self, *args, **options):
        target, action, yes = options['target'], options['action'], options['yes']
        if target == 'logs':
            self.clear_logs(action, yes)
        elif target == 'crud':
            self.maintain_crud(action, yes)
        elif target == 'community':
            self.reset_community(action, yes)
        else:
            self.reset_xss(action, yes)

    def clear_logs(self, action, yes):
        events = Event.objects.all()
        if action == 'all':
            description = 'toàn bộ nhật ký HTTP'
        else:
            try:
                days = int(action)
                if days < 1:
                    raise ValueError
                cutoff = timezone.now() - timedelta(days=days)
            except (ValueError, OverflowError):
                raise CommandError('Dùng logs all hoặc logs <số ngày nguyên dương>.') from None
            events = events.filter(created_at__lt=cutoff)
            description = f'nhật ký HTTP cũ hơn {days} ngày (trước {timezone.localtime(cutoff):%Y-%m-%d %H:%M:%S %Z})'
        if not self.confirm(f'Xóa {description}: {events.count()} bản ghi dự kiến.', yes):
            return
        with transaction.atomic():
            _, counts = events.delete()
        self.stdout.write(self.style.SUCCESS(f'Đã xóa {counts.get(Event._meta.label, 0)} nhật ký HTTP.'))
        self.stdout.write(f'Nhật ký còn lại: {Event.objects.count()}. Dữ liệu CRUD và Stored XSS không bị thay đổi.')

    def maintain_crud(self, action, yes):
        if action not in ('clear', 'reset', 'id'):
            raise CommandError('Dùng crud clear, crud reset hoặc crud id.')
        reset_id = action in ('reset', 'id')
        if reset_id and connection.vendor != 'sqlite':
            raise CommandError('Đặt lại ID chỉ được hỗ trợ với SQLite của Lab.')
        count = Item.objects.count()
        if action == 'id' and count:
            raise CommandError('CRUD còn dữ liệu. Dùng crud clear trước, hoặc crud reset để xóa và đặt lại ID.')
        message = {
            'clear': f'Xóa {count} bản ghi CRUD; giữ bộ đếm ID.',
            'reset': f'Xóa {count} bản ghi CRUD và đặt ID tiếp theo về 1.',
            'id': 'Đặt ID tiếp theo của bảng CRUD đang trống về 1.',
        }[action]
        if not self.confirm(message, yes):
            return
        with transaction.atomic():
            if action == 'id' and Item.objects.exists():
                raise CommandError('Bảng CRUD không còn trống; không đặt lại ID.')
            if action in ('clear', 'reset'):
                _, counts = Item.objects.all().delete()
                self.stdout.write(f'Đã xóa {counts.get(Item._meta.label, 0)} bản ghi CRUD.')
            if reset_id:
                with connection.cursor() as cursor:
                    cursor.execute('DELETE FROM sqlite_sequence WHERE name = %s', [Item._meta.db_table])
        if reset_id:
            self.stdout.write(self.style.SUCCESS('ID tiếp theo: 1 (nếu không có thao tác tạo mới khác).'))
        self.stdout.write(self.style.SUCCESS('Nhật ký HTTP và Stored XSS không bị thay đổi.'))

    def reset_xss(self, action, yes):
        if action != 'reset':
            raise CommandError('Dùng xss reset.')
        if connection.vendor != 'sqlite':
            raise CommandError('Đặt lại ID chỉ được hỗ trợ với SQLite của Lab.')
        models = (XssItem, XssPayload, StoredDemo)
        message = (
            f'Đặt lại Stored XSS: xóa {XssItem.objects.count()} bản ghi hiện tại, '
            f'{XssPayload.objects.count()} payload và {StoredDemo.objects.count()} payload kiểu cũ; '
            'khôi phục 3 bản ghi mẫu và đặt lại ID. Giữ nguyên CRUD và nhật ký HTTP.'
        )
        if not self.confirm(message, yes):
            return
        with transaction.atomic():
            for model in models:
                model.objects.all().delete()
            with connection.cursor() as cursor:
                for model in models:
                    cursor.execute('DELETE FROM sqlite_sequence WHERE name = %s', [model._meta.db_table])
            XssItem.objects.bulk_create([
                XssItem(id=i, name=name, quantity=quantity)
                for i, (name, quantity) in enumerate(SEED, 1)
            ])
        self.stdout.write(self.style.SUCCESS(
            'Đã đặt lại Stored XSS: 3 bản ghi mẫu (ID 1–3), 0 payload. '
            'ID dữ liệu mới bắt đầu từ 4, ID payload từ 1.'
        ))
        self.stdout.write('CRUD và nhật ký HTTP không bị thay đổi. Tải lại trang Lab để làm mới giao diện.')

    def reset_community(self, action, yes):
        if action != 'reset' or connection.vendor != 'sqlite':
            raise CommandError('Dùng community reset với SQLite của Lab.')
        if not self.confirm('Xóa bình luận và kết quả kiểm thử riêng; giữ tài khoản, phiên, CRUD và mô hình XSS.', yes):
            return
        with transaction.atomic():
            for model in (CookieObservation, IntegrityComment, CommunityComment):
                model.objects.all().delete()
                with connection.cursor() as cursor:
                    cursor.execute('DELETE FROM sqlite_sequence WHERE name = %s', [model._meta.db_table])
        self.stdout.write(self.style.SUCCESS('Đã đặt lại dữ liệu bình luận và kết quả thực nghiệm.'))
