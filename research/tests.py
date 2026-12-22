# Kiểm thử tự động
import csv
import gzip
import io
import json
from django.core.cache import cache
from django.test import TestCase, Client, override_settings
from .models import Event, Item, StoredDemo


class ResearchTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_X_LAB_REQUEST='research')

    def post(self, body, media='application/json'):
        return self.client.post('/api/research/items/', data=body, content_type=media)

    def test_raw_headers_reach_server_and_do_not_mutate_items(self):
        item = Item.objects.create(name='preserve', quantity=8)
        invalid = ['{"x', '[]', 'null', '{"Content-Type":2}',
                   '{"Host":"external"}', '{"X-Lab-Note":"a\\nb"}',
                   '{"Content-Type":"a","content-type":"b"}',
                   '{"X-Lab-Note":"Tiếng Việt"}']
        for raw in invalid:
            with self.subTest(raw=raw):
                response = self.client.post('/api/research/headers/validate/',
                    json.dumps({'headers_raw': raw}), content_type='application/json')
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json()['stage'], 'headers')
                self.assertEqual(Item.objects.get(pk=item.pk).quantity, 8)
                self.assertEqual(Item.objects.count(), 1)
                self.assertTrue(Event.objects.filter(path='/api/research/headers/validate/', status=400).exists())
        for raw in ['', '   ', '{}', '{"content-type":"text/plain"}', '{"Prefer":"return=minimal"}']:
            response = self.client.post('/api/research/headers/validate/',
                json.dumps({'headers_raw': raw}), content_type='application/json')
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()['valid'])

    def test_raw_empty_and_malformed_body_return_real_api_errors(self):
        for body in ['', '{"name":', '[]', '{"name":"sample","quantity":"wrong"}']:
            with self.subTest(body=body):
                self.assertEqual(self.post(body).status_code, 400)
                self.assertFalse(Item.objects.exists())

    def test_routing_404_and_missing_item_404_are_both_logged(self):
        for path in ['/api/research/not-found/', '/api/research/items/999999/']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 404)
            event = Event.objects.latest('id')
            self.assertEqual((event.path, event.status), (path, 404))
            self.assertIn('X-Lab-Server-Ms', response)
        self.assertIn('text/html', self.client.get('/api/research/not-found/')['Content-Type'])
        self.assertEqual(self.client.get('/api/research/items/999999/').json(), {'detail': 'Not found.'})

    def test_405_and_event_reads_do_not_self_log(self):
        self.assertEqual(self.client.post('/api/research/dataset/', '{}', content_type='application/json').status_code, 405)
        count = Event.objects.count()
        for path in ['/api/research/events/', '/api/research/events/?export=csv']:
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(Event.objects.count(), count)

    def test_log_limit_including_routing_404(self):
        Event.objects.bulk_create([Event(method='GET', path='/api/research/items/', status=200, latency_ms=1, size_bytes=1) for _ in range(500)])
        self.client.get('/api/research/not-found/')
        self.assertEqual(Event.objects.count(), 500)
        self.assertEqual(Event.objects.latest('id').status, 404)

    def test_early_middleware_rejection_has_no_measurement(self):
        count = Event.objects.count()
        r = self.client.get('/api/research/items/', REMOTE_ADDR='192.0.2.1')
        self.assertEqual(r.status_code, 403)
        self.assertNotIn('X-Lab-Server-Ms', r)
        self.assertEqual(Event.objects.count(), count)

    def test_single_workbench_and_natural_navigation(self):
        html = self.client.get('/').content.decode()
        self.assertNotIn('id="tn01"', html)
        self.assertEqual(html.count('id="request-form"'), 1)
        for code in ['TN01', 'TN02', 'TN03', 'TN04']:
            self.assertNotIn(code, html)
        for text in ['Kiểm tra dữ liệu JSON', 'Định dạng và nén dữ liệu', 'Bảo mật HTTP', 'href="#journal"', 'Hướng dẫn sử dụng']:
            self.assertIn(text, html)

    def test_crud_and_query(self):
        r = self.post('{"name":"synthetic","quantity":2}')
        self.assertEqual(r.status_code, 201)
        path = f'/api/research/items/{r.json()["id"]}/'
        self.assertEqual(self.client.get(path).json()['quantity'], 2)
        self.assertEqual(self.client.put(path, '{"name":"changed","quantity":3}', content_type='application/json').status_code, 200)
        self.assertEqual(self.client.patch(path, '{"quantity":7}', content_type='application/json').json()['name'], 'changed')
        self.assertEqual(len(self.client.get('/api/research/items/?q=changed&min_quantity=7').json()['items']), 1)
        deleted = self.client.delete(path)
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json(), {'message': 'Đã xóa bản ghi thành công.', 'id': r.json()['id']})
        self.assertEqual(self.client.get(path).status_code, 404)

    def test_delete_supports_204_no_content(self):
        first = self.post('{"name":"delete-query","quantity":1}').json()['id']
        r1 = self.client.delete(f'/api/research/items/{first}/?no_content=1')
        self.assertEqual(r1.status_code, 204)
        self.assertEqual(r1.content, b'')
        self.assertEqual(self.client.get(f'/api/research/items/{first}/').status_code, 404)
        second = self.post('{"name":"delete-prefer","quantity":2}').json()['id']
        r2 = self.client.delete(f'/api/research/items/{second}/', HTTP_PREFER='return=minimal')
        self.assertEqual(r2.status_code, 204)
        self.assertEqual(r2.content, b'')
        self.assertEqual(self.client.get(f'/api/research/items/{second}/').status_code, 404)

    def test_gzip_json_request_middleware(self):
        payload = json.dumps({'name': 'Gzipped Item', 'quantity': 9}).encode('utf-8')
        compressed = gzip.compress(payload, mtime=0)
        ok = self.client.post('/api/research/items/', data=compressed, content_type='application/json',
                              HTTP_CONTENT_ENCODING='gzip')
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(ok.json()['name'], 'Gzipped Item')
        self.assertEqual(ok['X-Lab-Request-Decompressed'], str(len(payload)))
        bad = self.client.post('/api/research/items/', data=b'not-a-valid-gzip-stream',
                               content_type='application/json', HTTP_CONTENT_ENCODING='gzip')
        self.assertEqual(bad.status_code, 400)
        # Multi-chunk 4 KB streaming decompression check (> 4096 B decompressed stops cleanly at max_bytes).
        big_payload = json.dumps({'name': 'A' * 9500, 'quantity': 1}).encode('utf-8')
        big_gzip = gzip.compress(big_payload, mtime=0)
        with override_settings(GZIP_JSON_MAX_DECOMPRESSED_BYTES=8500):
            too_large = self.client.post('/api/research/items/', data=big_gzip,
                                         content_type='application/json', HTTP_CONTENT_ENCODING='gzip')
        self.assertEqual(too_large.status_code, 413)

    def test_empty_list_missing_id_and_collection_methods(self):
        self.assertEqual(self.client.get('/api/research/items/').status_code, 200)
        self.assertEqual(self.client.get('/api/research/items/').json()['items'], [])
        for method in ['get', 'put', 'patch', 'delete']:
            response = self.client.generic(method.upper(), '/api/research/items/999999/', data='{}', content_type='application/json')
            self.assertEqual(response.status_code, 404)
            self.assertEqual(response.json(), {'detail': 'Not found.'})
        for method in ['put','patch','delete']:
            self.assertEqual(getattr(self.client, method)('/api/research/items/', data='{}',content_type='application/json').status_code,405)

    def test_store_fixture_creation_and_update_status(self):
        for expected in [201,200]:
            self.assertEqual(self.client.post('/api/research/xss/store/', '{"fixture":"synthetic"}',content_type='application/json').status_code,expected)

    def test_invalid_requests_preserve_database(self):
        Item.objects.create(name='preserve', quantity=8)
        before = list(Item.objects.values())
        for body, media, status in [('{', 'application/json', 400), ('{"name":"x"}', 'application/json', 400),
                                    ('{"name":"x","quantity":"no"}', 'application/json', 400),
                                    ('{"name":"x","quantity":-1}', 'application/json', 400),
                                    ('{"name":"x","quantity":1001}', 'application/json', 400),
                                    ('{"name":"x","quantity":1,"admin":true}', 'application/json', 400),
                                    ('{"name":"bad\\nctrl","quantity":1}', 'application/json', 400),
                                    ('[]', 'application/json', 400), ('x', 'text/plain', 415)]:
            with self.subTest(body=body):
                self.assertEqual(self.post(body, media).status_code, status)
                self.assertEqual(list(Item.objects.values()), before)

    def test_put_requires_all_fields_and_patch_validates(self):
        item = Item.objects.create(name='preserve', quantity=8)
        path = f'/api/research/items/{item.pk}/'
        for method, body in [('put', '{"quantity":1}'), ('patch', '{"quantity":-1}')]:
            self.assertEqual(getattr(self.client, method)(path, body, content_type='application/json').status_code, 400)
            item.refresh_from_db()
            self.assertEqual((item.name, item.quantity), ('preserve', 8))

    def test_query_validation(self):
        for query in ('min_quantity=no', 'min_quantity=-1', 'q=' + 'x' * 81):
            self.assertEqual(self.client.get('/api/research/items/?' + query).status_code, 400)

    def test_dataset_gzip_bytes_and_equivalence(self):
        baseline = None
        for representation in ('json', 'csv'):
            plain = self.client.get('/api/research/dataset/?representation=' + representation)
            zipped = self.client.get('/api/research/dataset/?representation=' + representation + '&encoding=gzip')
            self.assertEqual(zipped['Content-Encoding'], 'gzip')
            self.assertEqual(gzip.decompress(zipped.content), plain.content)
            self.assertEqual(int(zipped['Content-Length']), len(zipped.content))
            self.assertLess(len(zipped.content), len(plain.content))
            parsed = json.loads(plain.content) if representation == 'json' else list(csv.DictReader(io.StringIO(plain.content.decode())))
            normalized = [(int(r['id']), r['name'], int(r['quantity'])) for r in parsed]
            if baseline is None:
                baseline = normalized
            self.assertEqual(normalized, baseline)
            self.assertEqual(len(normalized), 100)
        # RFC 9110 Accept-Encoding negotiation when encoding param is omitted, plus 1-row GZip framing overhead.
        negotiated = self.client.get('/api/research/dataset/?representation=json', HTTP_ACCEPT_ENCODING='gzip, deflate')
        self.assertEqual(negotiated['Content-Encoding'], 'gzip')
        tiny_plain = self.client.get('/api/research/dataset/?count=1&name=A&quantity=1&representation=json&encoding=identity')
        tiny_gzip = self.client.get('/api/research/dataset/?count=1&name=A&quantity=1&representation=json&encoding=gzip')
        self.assertGreater(len(tiny_gzip.content), len(tiny_plain.content))
        self.assertEqual(gzip.decompress(tiny_gzip.content), tiny_plain.content)

    def test_dataset_etag_and_304_not_modified(self):
        url = '/api/research/dataset/?count=20&representation=json&encoding=identity'
        first = self.client.get(url)
        self.assertEqual(first.status_code, 200)
        etag = first['ETag']
        self.assertTrue(etag.startswith('"') and etag.endswith('"'))
        self.assertEqual(first['Cache-Control'], 'no-cache')
        self.assertEqual(first['X-Lab-Cache-Status'], 'MISS-200')
        # Matching ETag returns 304 with 0-byte body.
        cached = self.client.get(url, HTTP_IF_NONE_MATCH=etag)
        self.assertEqual(cached.status_code, 304)
        self.assertEqual(cached.content, b'')
        self.assertEqual(cached['ETag'], etag)
        self.assertEqual(cached['X-Lab-Encoded-Bytes'], '0')
        self.assertEqual(cached['X-Lab-Cache-Status'], 'HIT-304')
        # Different representation/encoding produces a distinct strong ETag and misses cache.
        gzipped = self.client.get('/api/research/dataset/?count=20&representation=json&encoding=gzip', HTTP_IF_NONE_MATCH=etag)
        self.assertEqual(gzipped.status_code, 200)
        self.assertNotEqual(gzipped['ETag'], etag)
        # Changed dataset content also misses cache and issues a new ETag.
        changed = self.client.get('/api/research/dataset/?count=21&representation=json&encoding=identity', HTTP_IF_NONE_MATCH=etag)
        self.assertEqual(changed.status_code, 200)
        self.assertNotEqual(changed['ETag'], etag)

    def test_synthetic_access_control(self):
        for token, expected in [('', 401), ('bad', 401), ('lab-reader', 403), ('lab-writer', 200)]:
            with self.subTest(token=token):
                self.assertEqual(self.client.get('/api/research/probe/', HTTP_AUTHORIZATION='Bearer ' + token if token else '').status_code, expected)

    def test_basic_auth_synthetic_identities(self):
        import base64
        def b64(text):
            return 'Basic ' + base64.b64encode(text.encode('utf-8')).decode('ascii')
        reader = self.client.get('/api/research/probe/', HTTP_AUTHORIZATION=b64('lab-reader:demo'))
        self.assertEqual(reader.status_code, 403)
        self.assertEqual(reader.json()['scheme'], 'Basic')
        self.assertEqual(reader.json()['decoded_basic'], 'lab-reader:demo')
        writer = self.client.get('/api/research/probe/', HTTP_AUTHORIZATION=b64('lab-writer:demo'))
        self.assertEqual(writer.status_code, 200)
        self.assertEqual(writer.json()['scheme'], 'Basic')
        self.assertEqual(writer.json()['decoded_basic'], 'lab-writer:demo')
        for bad_auth in ('Basic !!!not-base64!!!', b64('unknown:pass')):
            self.assertEqual(self.client.get('/api/research/probe/', HTTP_AUTHORIZATION=bad_auth).status_code, 401)

    def test_rate_is_not_reset_by_headers(self):
        unauth = self.client.get('/api/research/rate/')
        self.assertEqual(unauth.status_code, 401)
        self.assertIn('Bearer', unauth['WWW-Authenticate'])
        for i in range(8):
            r = self.client.get('/api/research/rate/', HTTP_AUTHORIZATION='Bearer lab-reader', HTTP_X_LAB_WINDOW=str(i))
            self.assertEqual(r.status_code, 200 if i < 5 else 429)
        self.assertEqual(self.client.get('/api/research/rate/', HTTP_AUTHORIZATION='Bearer lab-writer').status_code, 200)

    def test_stored_xss_is_fixed_and_isolated(self):
        path = '/api/research/xss/'
        self.assertEqual(self.client.get(path + 'render/').status_code, 404)
        self.assertEqual(self.client.post(path + 'store/', '{"fixture":"<script>arbitrary</script>"}', content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post(path + 'store/', '{"fixture":"synthetic"}', content_type='application/json').status_code, 201)
        from .views import PAYLOAD
        self.assertEqual(StoredDemo.objects.get(pk=1).payload, PAYLOAD)
        before = self.client.get(path + 'render/?mode=vulnerable')
        after = self.client.get(path + 'render/?mode=escaped')
        for r in (before, after):
            self.assertIn('sandbox allow-scripts;', r['Content-Security-Policy'])
            self.assertNotIn('allow-same-origin', r['Content-Security-Policy'])
            self.assertIn("connect-src 'none'", r['Content-Security-Policy'])
        self.assertIn(b'&lt;script&gt;', after.content)
        self.assertIn(b'<script nonce=', before.content)
        self.assertIn("script-src 'self'", self.client.get('/')['Content-Security-Policy'])

    def test_non_local_and_cross_origin_are_blocked(self):
        self.assertEqual(self.client.get('/', REMOTE_ADDR='192.168.1.20').status_code, 403)
        self.assertEqual(self.client.get('/', HTTP_ORIGIN='https://other.invalid').status_code, 403)
        self.assertEqual(self.client.get('/', HTTP_SEC_FETCH_SITE='cross-site').status_code, 403)
        self.assertEqual(Client().post('/api/research/items/', '{}', content_type='application/json').status_code, 403)
        self.assertEqual(self.client.get('/', HTTP_ORIGIN='http://testserver').status_code, 200)

    def test_removed_urls_and_dependencies(self):
        from django.conf import settings
        self.assertFalse({'accounts', 'authentication', 'security_lab', 'monitoring', 'webui', 'django.contrib.admin'} & set(settings.INSTALLED_APPS))
        for path in ('/admin/', '/login/', '/register/', '/profile/', '/users/', '/playground/', '/fuzzing/', '/xss/reflected/', '/api/login/', '/api/practice/data/', '/lab/'):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_log_redaction_and_csv(self):
        self.client.get('/api/research/items/?token=synthetic-secret', HTTP_AUTHORIZATION='Bearer private-value', HTTP_X_LAB_NOTE='sensitive-note')
        row = Event.objects.latest('id')
        self.assertEqual(row.path, '/api/research/items/')
        self.assertNotIn('secret', str(row.__dict__))
        exported = self.client.get('/api/research/events/?export=csv')
        self.assertEqual(exported.status_code, 200)
        self.assertNotIn(b'private-value', exported.content)
        self.assertNotIn(b'sensitive-note', exported.content)
        self.assertNotIn(b'synthetic-secret', exported.content)

    def test_row_limit(self):
        Item.objects.bulk_create([Item(name='synthetic', quantity=1) for _ in range(200)])
        # Malformed JSON or wrong Content-Type must still fail at parser/media-type stage (400/415) before 409 row limit.
        self.assertEqual(self.post('{', 'application/json').status_code, 400)
        self.assertEqual(self.post('raw', 'text/plain').status_code, 415)
        self.assertEqual(self.post('{"name":"extra","quantity":1}').status_code, 409)

    def test_server_console_redacts_query(self):
        import logging
        from .logging_filters import RedactRequestLine
        record = logging.LogRecord('django.server', logging.INFO, '', 0, '"%s" %s %s',
                                   ('GET /api/research/items/?token=private-value HTTP/1.1', 200, 63), None)
        RedactRequestLine().filter(record)
        self.assertNotIn('private-value', record.getMessage())
        self.assertIn('/api/research/items/', record.getMessage())

    def test_custom_dataset_is_bounded_and_equivalent(self):
        from urllib.parse import urlencode
        query = urlencode({'count': 17, 'name': 'Tùy chỉnh', 'quantity': 9})
        baseline = None
        for representation in ('json', 'csv'):
            url = '/api/research/dataset/?' + query + '&representation=' + representation
            plain = self.client.get(url)
            zipped = self.client.get(url + '&encoding=gzip')
            self.assertEqual(gzip.decompress(zipped.content), plain.content)
            parsed = json.loads(plain.content) if representation == 'json' else list(csv.DictReader(io.StringIO(plain.content.decode())))
            normalized = [(int(r['id']), r['name'], int(r['quantity'])) for r in parsed]
            self.assertEqual(len(normalized), 17)
            self.assertEqual(normalized[0], (1, 'Tùy chỉnh 001', 9))
            if baseline is None:
                baseline = normalized
            self.assertEqual(normalized, baseline)
        for query in ('count=0', 'count=501', 'count=no', 'quantity=1001', 'quantity=-1', 'name=', 'name=' + 'x' * 81):
            self.assertEqual(self.client.get('/api/research/dataset/?' + query).status_code, 400)

    def test_xss_custom_message_is_always_text(self):
        message = '<script>arbitrary()</script>'
        r = self.client.post('/api/research/xss/store/', json.dumps({'fixture': 'synthetic', 'message': message}), content_type='application/json')
        self.assertEqual(r.status_code, 201)
        from .views import PAYLOAD
        stored = StoredDemo.objects.get(pk=1).payload
        self.assertTrue(stored.startswith(PAYLOAD))
        self.assertIn('&lt;script&gt;arbitrary()', stored)
        for message in ('x' * 201, 42, {}):
            self.assertEqual(self.client.post('/api/research/xss/store/', json.dumps({'fixture': 'synthetic', 'message': message}), content_type='application/json').status_code, 400)

