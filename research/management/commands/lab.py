from argparse import RawDescriptionHelpFormatter
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from research.models import CommunityComment, CookieObservation, IntegrityComment, Event, Item, StoredDemo, XssItem, XssPayload
from research.xss_lab import SEED
from research.visibility import community_visible, set_community_visibility, stored_community_visibility


class Command(BaseCommand):
    help = '''Quản lý dữ liệu và giao diện HTTP Data Processing Lab.

Các lệnh (đặt sau python manage.py lab):
  logs all          Xóa toàn bộ nhật ký HTTP.
  logs <số ngày>    Xóa nhật ký cũ hơn số ngày chỉ định (số nguyên dương).
  crud clear        Xóa dữ liệu CRUD, giữ bộ đếm ID.
  crud reset        Xóa dữ liệu CRUD, đặt ID tiếp theo về 1.
  crud id           Đặt ID tiếp theo về 1 khi bảng CRUD trống.
  xss reset         Khôi phục 3 sản phẩm mẫu Stored XSS, xóa payload.
  community reset   Xóa bình luận và kết quả thực nghiệm mở rộng.
  community show    Hiện mục Stored XSS — Bình luận và phiên đăng nhập.
  community hide    Ẩn mục mở rộng; giữ nguyên API và dữ liệu.
  community status  Xem trạng thái hiển thị của mục mở rộng.

Ví dụ:
  python manage.py lab logs 7 --yes
  python manage.py lab xss reset --yes
  python manage.py lab community show

Lệnh xóa/đặt lại cần xác nhận YES, trừ khi có --yes.
Lệnh hiện/ẩn/trạng thái không cần --yes; tải lại trang sau khi đổi.
Dừng server và sao lưu SQLite trước khi xóa/đặt lại dữ liệu.'''

    def create_parser(self, prog_name, subcommand, **kwargs):
        kwargs.setdefault('formatter_class', RawDescriptionHelpFormatter)
        return super().create_parser(prog_name, subcommand, **kwargs)

    def add_arguments(self, parser):
        parser.add_argument('target', choices=('logs', 'crud', 'xss', 'community'),
                            help='Nhóm chức năng cần quản lý.')
        parser.add_argument('action', help='Thao tác tương ứng với nhóm đã chọn (xem danh sách trên).')
        parser.add_argument('--yes', action='store_true', help='Bỏ qua bước nhập YES khi xóa hoặc đặt lại dữ liệu.')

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
            if action in ('show', 'hide', 'status'):
                self.manage_community_visibility(action)
            else:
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
            raise CommandError('Dùng community reset (SQLite), show, hide hoặc status.')
        if not self.confirm('Xóa bình luận và kết quả kiểm thử riêng; giữ tài khoản, phiên, CRUD và mô hình XSS.', yes):
            return
        with transaction.atomic():
            for model in (CookieObservation, IntegrityComment, CommunityComment):
                model.objects.all().delete()
                with connection.cursor() as cursor:
                    cursor.execute('DELETE FROM sqlite_sequence WHERE name = %s', [model._meta.db_table])
        self.stdout.write(self.style.SUCCESS('Đã đặt lại dữ liệu bình luận và kết quả thực nghiệm.'))

    def manage_community_visibility(self, action):
        try:
            if action != 'status':
                set_community_visibility(action == 'show')
            stored = stored_community_visibility()
            visible = community_visible()
        except OSError as exc:
            raise CommandError(f'Không thể truy cập cấu hình hiển thị: {exc}') from exc
        self.stdout.write(f'Cấu hình lưu trên máy: {"Hiện" if stored else "Ẩn"}.')
        self.stdout.write(f'Trạng thái hiệu lực: {"Hiện" if visible else "Ẩn"}.')
        if settings.LAB_SHOW_COMMUNITY_XSS is not None:
            self.stdout.write(self.style.WARNING(
                'LAB_SHOW_COMMUNITY_XSS đang ghi đè cấu hình. Bỏ biến môi trường và khởi động lại server để dùng cấu hình lưu.'))
        if action != 'status':
            self.stdout.write('Tải lại trang Lab để cập nhật menu. API và dữ liệu không thay đổi.')
