from datetime import timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command, CommandError
from django.test import TestCase, SimpleTestCase, override_settings
from django.utils import timezone

from research.models import Event, Item, StoredDemo, XssItem, XssPayload
from research.visibility import community_visible


class CommunityVisibilityTests(SimpleTestCase):
    def test_visibility_persists_without_database_changes(self):
        with TemporaryDirectory() as directory, override_settings(
            LAB_COMMUNITY_VISIBILITY_FILE=Path(directory) / 'community-ui.txt',
            LAB_SHOW_COMMUNITY_XSS=None,
        ):
            self.assertFalse(community_visible())
            output = StringIO()
            call_command('lab', 'community', 'show', stdout=output)
            self.assertTrue(community_visible())
            self.assertTrue(self.client.get('/').context['show_community_xss'])
            call_command('lab', 'community', 'status', stdout=output)
            with override_settings(LAB_SHOW_COMMUNITY_XSS=False):
                self.assertFalse(community_visible())
            call_command('lab', 'community', 'hide', stdout=output)
            self.assertFalse(community_visible())
            self.assertFalse(self.client.get('/').context['show_community_xss'])
            self.assertIn('Trạng thái hiệu lực:', output.getvalue())


class MaintenanceTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.item = Item.objects.create(name='CRUD item', quantity=3)
        self.xss_items = list(XssItem.objects.values_list('id', 'name', 'quantity'))
        self.payload = XssPayload.objects.create(method='GET', source='fixture')
        self.legacy = StoredDemo.objects.create(payload='fixture')

    def event(self, age):
        event = Event.objects.create(method='GET', path='/api/research/items/', status=200,
                                     latency_ms=1, size_bytes=5)
        Event.objects.filter(pk=event.pk).update(created_at=self.now - age)
        return event

    def command(self, *args, yes=True):
        output = StringIO()
        call_command('lab', *args, stdout=output, yes=yes)
        return output.getvalue()

    def assert_xss_preserved(self):
        self.assertEqual(list(XssItem.objects.values_list('id', 'name', 'quantity')), self.xss_items)
        self.assertTrue(XssPayload.objects.filter(pk=self.payload.pk).exists())
        self.assertTrue(StoredDemo.objects.filter(pk=self.legacy.pk).exists())

    def test_logs_all_preserves_crud_and_xss(self):
        self.event(timedelta(days=1))
        self.event(timedelta(days=8))
        self.command('logs', 'all')
        self.assertFalse(Event.objects.exists())
        self.assertTrue(Item.objects.filter(pk=self.item.pk).exists())
        self.assert_xss_preserved()

    def test_logs_days_uses_exact_time_cutoff(self):
        old = self.event(timedelta(days=2, seconds=1))
        boundary = self.event(timedelta(days=2))
        recent = self.event(timedelta(days=1))
        with patch('research.management.commands.lab.timezone.now', return_value=self.now):
            self.command('logs', '2')
        self.assertFalse(Event.objects.filter(pk=old.pk).exists())
        self.assertEqual(set(Event.objects.values_list('pk', flat=True)), {boundary.pk, recent.pk})
        self.assert_xss_preserved()

    def test_crud_clear_keeps_sequence_and_other_tables(self):
        event = self.event(timedelta())
        self.command('crud', 'clear')
        self.assertFalse(Item.objects.exists())
        new_item = Item.objects.create(name='new', quantity=1)
        self.assertGreater(new_item.pk, self.item.pk)
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())
        self.assert_xss_preserved()

    def test_crud_reset_clears_and_restarts_sequence(self):
        event = self.event(timedelta())
        self.command('crud', 'reset')
        self.assertFalse(Item.objects.exists())
        self.assertEqual(Item.objects.create(name='new', quantity=1).pk, 1)
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())
        self.assert_xss_preserved()

    def test_id_only_requires_empty_table(self):
        with self.assertRaises(CommandError):
            self.command('crud', 'id')
        self.assertTrue(Item.objects.filter(pk=self.item.pk).exists())
        self.command('crud', 'clear')
        self.command('crud', 'id')
        self.assertEqual(Item.objects.create(name='new', quantity=1).pk, 1)
        self.assert_xss_preserved()

    def test_xss_reset_restores_seed_clears_payloads_and_resets_ids(self):
        event = self.event(timedelta())
        XssItem.objects.all().delete()
        XssItem.objects.create(id=99, name='Modified', quantity=1)
        XssPayload.objects.create(id=99, method='POST', source='another fixture')
        StoredDemo.objects.create(id=99, payload='legacy')
        output = self.command('xss', 'reset')
        self.assertIn('0 payload', output)
        self.assertEqual(list(XssItem.objects.order_by('pk').values_list('id', 'name', 'quantity')),
                         [(1, 'Laptop', 10), (2, 'Bàn phím', 20), (3, 'Màn hình', 15)])
        self.assertFalse(XssPayload.objects.exists())
        self.assertFalse(StoredDemo.objects.exists())
        self.assertEqual(XssItem.objects.create(name='New', quantity=1).pk, 4)
        self.assertEqual(XssPayload.objects.create(method='GET', source='fixture').pk, 1)
        self.assertEqual(StoredDemo.objects.create(payload='fixture').pk, 1)
        self.assertTrue(Item.objects.filter(pk=self.item.pk).exists())
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())
        self.command('xss', 'reset')
        self.assertEqual(XssItem.objects.count(), 3)
        self.assertFalse(XssPayload.objects.exists())
        self.assertFalse(StoredDemo.objects.exists())

    def test_xss_reset_rolls_back_on_seed_failure(self):
        event = self.event(timedelta())
        with patch('research.management.commands.lab.XssItem.objects.bulk_create', side_effect=RuntimeError('seed failed')):
            with self.assertRaises(RuntimeError):
                self.command('xss', 'reset')
        self.assert_xss_preserved()
        self.assertTrue(Item.objects.filter(pk=self.item.pk).exists())
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())

    def test_cancellation_and_invalid_arguments_do_not_delete(self):
        self.event(timedelta(days=10))
        with patch('builtins.input', return_value='NO'):
            self.command('logs', 'all', yes=False)
            self.command('crud', 'reset', yes=False)
            self.command('xss', 'reset', yes=False)
        for args in [('logs', '0'), ('logs', '-1'), ('logs', 'bad'), ('crud', 'bad'), ('xss', 'bad')]:
            with self.subTest(args=args), self.assertRaises(CommandError):
                self.command(*args)
        self.assertEqual(Event.objects.count(), 1)
        self.assertTrue(Item.objects.filter(pk=self.item.pk).exists())
        self.assert_xss_preserved()
