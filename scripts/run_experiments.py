# Công cụ thực nghiệm
"""Four bounded experiment groups over real localhost HTTP; standard library only."""
import argparse
import base64
import csv
import gzip
import hashlib
from html import escape
import io
import json
from pathlib import Path
import sqlite3
import time
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from urllib.error import HTTPError
from urllib.parse import urlencode


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise RuntimeError('Redirect refused')


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--port', type=int, default=8000)
parser.add_argument('--isolated-db', required=True, help='New isolated-*.sqlite3 file printed by run_isolated_lab.py')
parser.add_argument('--output', default='.verification/research-results.csv')
parser.add_argument('--dataset-count', type=int, default=100)
parser.add_argument('--dataset-name', default='Dữ liệu giả HTTP')
parser.add_argument('--dataset-quantity', type=int, default=3)
args = parser.parse_args()
isolated_db = Path(args.isolated_db).resolve()
verification_dir = Path(__file__).resolve().parents[1] / '.verification'
if isolated_db.parent != verification_dir or not isolated_db.name.startswith('isolated-') or not isolated_db.is_file():
    parser.error('Only an existing isolated-*.sqlite3 directly inside .verification is allowed')
if not 1 <= args.dataset_count <= 500 or not 0 <= args.dataset_quantity <= 1000 or not 1 <= len(args.dataset_name.strip()) <= 80:
    parser.error('Dataset vượt giới hạn count/name/quantity')
if not 1 <= args.port <= 65535:
    parser.error('Invalid port')
base = f'http://127.0.0.1:{args.port}/api/research/'
opener = build_opener(ProxyHandler({}), NoRedirect())
with opener.open(f'http://127.0.0.1:{args.port}/', timeout=5) as identity:
    if identity.headers.get('X-Lab-Isolated-Database') != isolated_db.name:
        parser.error('Server does not identify this isolated database. No experiment requests were sent.')
rows = []


def call(group, case, method, path, expected, body=None, headers=None, check=None):
    hdr = {'Content-Type': 'application/json', 'X-Lab-Request': 'research', 'Accept-Encoding': 'gzip, identity'}
    hdr.update(headers or {})
    payload = body if isinstance(body, bytes) else (body.encode() if isinstance(body, str) else (json.dumps(body).encode() if body is not None else None))
    start = time.perf_counter()
    try:
        response = opener.open(Request(base + path, data=payload, headers=hdr, method=method), timeout=10)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        status = response.status
        response_headers = dict(response.headers.items())
    latency = (time.perf_counter() - start) * 1000
    decoded = gzip.decompress(raw) if response_headers.get('Content-Encoding') == 'gzip' else raw
    try:
        data = json.loads(decoded)
    except (ValueError, UnicodeDecodeError):
        data = None
    result = {'status': status, 'raw': raw, 'decoded': decoded, 'data': data, 'headers': response_headers}
    if callable(expected):
        expected = expected(result)
    passed = status == expected and (check(result) if check else True)
    row = {'group': group, 'case': case, 'method': method, 'path': path.split('?')[0],
           'expected': expected, 'actual': status, 'passed': passed, 'latency_ms': round(latency, 3),
           'raw_body_bytes': len(raw), 'decoded_bytes': len(decoded), 'note': ''}
    rows.append(row)
    print(f'{group} {case}: {"PASS" if passed else "FAIL"} expected={expected} actual={status} {latency:.3f}ms raw={len(raw)}B')
    return result


def db_snapshot():
    db = isolated_db
    with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as conn:
        return conn.execute('SELECT id,name,quantity FROM research_item ORDER BY id').fetchall()


def tn01():
    created = call('TN01', 'POST create', 'POST', 'items/', 201, {'name': 'TN01 synthetic', 'quantity': 3})
    item_id = created['data']['id']
    path = f'items/{item_id}/'
    try:
        call('TN01', 'GET read', 'GET', path, 200, check=lambda r: r['data']['quantity'] == 3)
        call('TN01', 'PUT replace', 'PUT', path, 200, {'name': 'TN01 replaced', 'quantity': 4}, check=lambda r: r['data']['name'] == 'TN01 replaced')
        call('TN01', 'PATCH partial', 'PATCH', path, 200, {'quantity': 7}, check=lambda r: r['data']['quantity'] == 7 and r['data']['name'] == 'TN01 replaced')
        call('TN01', 'GET query', 'GET', 'items/?q=TN01&min_quantity=7', 200, check=lambda r: any(i['id'] == item_id for i in r['data']['items']))
        call('TN01', 'DELETE', 'DELETE', path, 200, check=lambda r: r['data'] == {'message': 'Đã xóa bản ghi thành công.', 'id': item_id})
        call('TN01', 'GET deleted', 'GET', path, 404)
        created_204 = call('TN01', 'POST for 204', 'POST', 'items/', 201, {'name': 'TN01 204', 'quantity': 1})
        id_204 = created_204['data']['id']
        call('TN01', 'DELETE 204 Prefer', 'DELETE', f'items/{id_204}/', 204, headers={'Prefer': 'return=minimal'},
             check=lambda r: r['raw'] == b'')
        call('TN01', 'GET deleted 204', 'GET', f'items/{id_204}/', 404)
    finally:
        if any(i[0] == item_id for i in db_snapshot()):
            call('TN01', 'cleanup', 'DELETE', path, 200)


def tn02():
    cases = [('malformed', '{', 'application/json', 400),
             ('missing field', {'name': 'demo'}, 'application/json', 400),
             ('wrong type', {'name': 'demo', 'quantity': 'abc'}, 'application/json', 400),
             ('out of range', {'name': 'demo', 'quantity': 1001}, 'application/json', 400),
             ('media type', 'name=demo', 'text/plain', 415)]
    for name, body, media_type, expected in cases:
        before = db_snapshot()
        call('TN02', name, 'POST', 'items/', expected, body, {'Content-Type': media_type})
        unchanged = before == db_snapshot()
        rows[-1]['passed'] &= unchanged
        rows[-1]['note'] = 'SQLite unchanged' if unchanged else 'SQLITE CHANGED'


def tn03():
    reference = None
    config = urlencode({'count': args.dataset_count, 'name': args.dataset_name, 'quantity': args.dataset_quantity})
    for representation in ('json', 'csv'):
        original = None
        for encoding in ('identity', 'gzip'):
            r = call('TN03', representation + '/' + encoding, 'GET', f'dataset/?{config}&representation={representation}&encoding={encoding}', 200)
            if encoding == 'identity':
                original = r['decoded']
            valid = r['decoded'] == original
            valid &= len(r['raw']) == int(r['headers']['Content-Length']) == int(r['headers']['X-Lab-Encoded-Bytes'])
            valid &= len(r['decoded']) == int(r['headers']['X-Lab-Uncompressed-Bytes'])
            if encoding == 'gzip':
                valid &= r['raw'].startswith(b'\x1f\x8b') and r['headers'].get('Content-Encoding') == 'gzip'
            parsed = json.loads(r['decoded']) if representation == 'json' else list(csv.DictReader(io.StringIO(r['decoded'].decode())))
            normalized = [{'id': int(i['id']), 'name': i['name'], 'quantity': int(i['quantity'])} for i in parsed]
            if reference is None:
                reference = normalized
            valid &= normalized == reference and len(normalized) == args.dataset_count
            saved = (1 - len(r['raw']) / len(r['decoded'])) * 100
            rows[-1]['passed'] &= valid
            rows[-1]['note'] = f'saved={saved:.2f}%; sha256(decoded)={hashlib.sha256(r["decoded"]).hexdigest()}; content-type={r["headers"].get("Content-Type")}; content-encoding={r["headers"].get("Content-Encoding", "identity")}'
    # Small 1-row payload boundary: GZip >=18-byte RFC 1952 header+trailer overhead makes compressed size larger than raw.
    small_plain = call('TN03', 'small 1-row json/identity', 'GET', 'dataset/?count=1&name=A&quantity=1&representation=json&encoding=identity', 200)
    small_gzip = call('TN03', 'small 1-row json/gzip overhead', 'GET', 'dataset/?count=1&name=A&quantity=1&representation=json&encoding=gzip', 200,
                      check=lambda r: len(r['raw']) > len(small_plain['raw']) and r['decoded'] == small_plain['decoded'])
    rows[-1]['note'] = f'raw_plain={len(small_plain["raw"])}B -> gzip={len(small_gzip["raw"])}B (RFC 1952 framing overhead)'
    # Standard RFC 9110 Accept-Encoding negotiation when encoding param is omitted.
    call('TN03', 'accept-encoding gzip negotiation', 'GET', f'dataset/?{config}&representation=json', 200,
         headers={'Accept-Encoding': 'gzip'},
         check=lambda r: r['headers'].get('Content-Encoding') == 'gzip' and r['raw'].startswith(b'\x1f\x8b'))
    call('TN03', 'accept-encoding identity negotiation', 'GET', f'dataset/?{config}&representation=json', 200,
         headers={'Accept-Encoding': 'identity'},
         check=lambda r: 'Content-Encoding' not in r['headers'])
    # ETag / If-None-Match -> 304 Not Modified
    first = call('TN03', 'etag miss 200', 'GET', f'dataset/?{config}&representation=json&encoding=identity', 200,
                 check=lambda r: bool(r['headers'].get('ETag')))
    etag = first['headers'].get('ETag', '')
    call('TN03', 'etag hit 304', 'GET', f'dataset/?{config}&representation=json&encoding=identity', 304,
         headers={'If-None-Match': etag}, check=lambda r: r['raw'] == b'' and r['headers'].get('X-Lab-Cache-Status') == 'HIT-304')
    # Request-side GzipJsonRequestMiddleware (201, 400 invalid, 413 oversized)
    gz_raw = json.dumps({'name': 'TN03 Gzip Request', 'quantity': 5}).encode('utf-8')
    gz_ok = call('TN03', 'gzip request 201', 'POST', 'items/', 201, gzip.compress(gz_raw, mtime=0),
                 headers={'Content-Type': 'application/json', 'Content-Encoding': 'gzip'},
                 check=lambda r: r['headers'].get('X-Lab-Request-Decompressed') == str(len(gz_raw)))
    if gz_ok['data'] and gz_ok['data'].get('id'):
        call('TN03', 'gzip cleanup', 'DELETE', f'items/{gz_ok["data"]["id"]}/', 200)
    call('TN03', 'gzip invalid 400', 'POST', 'items/', 400, b'not-valid-gzip',
         headers={'Content-Type': 'application/json', 'Content-Encoding': 'gzip'})
    bomb_raw = json.dumps({'name': 'A' * 17000, 'quantity': 1}).encode('utf-8')
    call('TN03', 'gzip bomb 413', 'POST', 'items/', 413, gzip.compress(bomb_raw, mtime=0),
         headers={'Content-Type': 'application/json', 'Content-Encoding': 'gzip'})


def tn04():
    for name, token, expected in [('missing', None, 401), ('invalid', 'invalid', 401), ('reader', 'lab-reader', 403), ('writer', 'lab-writer', 200)]:
        call('TN04', name, 'GET', 'probe/', expected, headers={'Authorization': 'Bearer ' + token} if token else {},
             check=(lambda r: 'Bearer' in r['headers'].get('WWW-Authenticate', '')) if expected == 401 else None)
    call('TN04', 'rate unauthenticated 401', 'GET', 'rate/', 401, headers={},
         check=lambda r: 'Bearer' in r['headers'].get('WWW-Authenticate', ''))
    for name, cred, expected in [('basic reader', 'lab-reader:demo', 403), ('basic writer', 'lab-writer:demo', 200), ('basic bad', 'nobody:wrong', 401)]:
        encoded = base64.b64encode(cred.encode('utf-8')).decode('ascii')
        call('TN04', name, 'GET', 'probe/', expected, headers={'Authorization': 'Basic ' + encoded})
    remaining = None
    for i in range(8):
        # Infer remaining budget from first actual response; verify subsequent sequence.
        expected = (lambda r: 429 if r['status'] == 429 else 200) if remaining is None else (200 if i < remaining else 429)
        r = call('TN04', f'rate {i+1}', 'GET', 'rate/', expected, headers={'Authorization': 'Bearer lab-reader'})
        if remaining is None:
            remaining = max(0, 6 - r['data']['request']) if r['status'] == 200 else 0
            rows[-1]['expected'] = 200 if remaining else 429
            rows[-1]['passed'] = r['status'] == rows[-1]['expected'] and r['status'] in (200, 429)
        rows[-1]['note'] = f'initial remaining budget={remaining}; max 8 sequential requests'
    call('TN04', 'store fixed fixture', 'POST', 'xss/store/', lambda r: 201 if r['status'] == 201 else 200, {'fixture': 'synthetic'})
    with sqlite3.connect(isolated_db.as_uri() + '?mode=ro', uri=True) as conn:
        rows[-1]['passed'] &= conn.execute('SELECT marker FROM research_storeddemo WHERE id=1').fetchone() == ('synthetic',)
        stored_payload = conn.execute('SELECT payload FROM research_storeddemo WHERE id=1').fetchone()[0]
        rows[-1]['passed'] &= '<script>' in stored_payload and 'document.body.dataset.executed' in stored_payload
    for mode in ('vulnerable', 'escaped'):
        r = call('TN04', 'stored XSS ' + mode, 'GET', 'xss/render/?mode=' + mode, 200)
        policy = r['headers'].get('Content-Security-Policy', '')
        rows[-1]['passed'] &= 'sandbox allow-scripts;' in policy and 'allow-same-origin' not in policy and "connect-src 'none'" in policy
        rows[-1]['passed'] &= (b'&lt;script&gt;' in r['raw']) if mode == 'escaped' else (b'document.body.dataset.executed="yes"' in r['raw'])
        rows[-1]['note'] = 'HTTP/storage/CSP only; browser execution must be verified in UI'

    # Current Stored XSS V2: store, retrieve, render and check the separate
    # synthetic data API. Direct calls below are not evidence of JS execution.
    def xss_snapshot():
        with sqlite3.connect(isolated_db.as_uri() + '?mode=ro', uri=True) as conn:
            return conn.execute('SELECT id,name,quantity FROM research_xssitem ORDER BY id').fetchall()

    before = xss_snapshot()
    crud_before = db_snapshot()
    source = '<script>lab.demo("GET", {});</script>'
    saved = call('TN04', 'V2 save', 'POST', 'xss/payloads/', 201, {'source': source})
    payload_id = saved['data']['id']
    with sqlite3.connect(isolated_db.as_uri() + '?mode=ro', uri=True) as conn:
        rows[-1]['passed'] &= conn.execute('SELECT source FROM research_xsspayload WHERE id=?', (payload_id,)).fetchone() == (source,)
    rows[-1]['passed'] &= xss_snapshot() == before
    call('TN04', 'V2 list', 'GET', 'xss/payloads/', 200,
         check=lambda r: any(p['id'] == payload_id and p['source'] == source for p in r['data']['payloads']))
    for mode in ('vulnerable', 'escaped'):
        response = call('TN04', 'V2 render ' + mode, 'GET',
                        f'xss/render/{payload_id}/?mode={mode}&run=verification_12345678', 200)
        policy = response['headers'].get('Content-Security-Policy', '')
        rows[-1]['passed'] &= 'sandbox allow-scripts;' in policy and 'allow-same-origin' not in policy and "connect-src 'none'" in policy
        expected_html = escape(source).encode() if mode == 'escaped' else b'lab.demo("GET",{});'
        rows[-1]['passed'] &= expected_html in response['raw'] and b'sessionid=' not in response['raw'] and xss_snapshot() == before
        rows[-1]['note'] = 'HTML/CSP and SQLite only; JS execution requires actual browser'
    # Render all behavior categories and verify fixtures never write XSS/CRUD data.
    for kind, source, expected_ops in (
        ('DOM', '<script>lab.demo("DOM", {"text":"Demo"});</script>', [{'action':'DOM','params':{'text':'Demo'}}]),
        ('COOKIE', '<script>lab.demo("COOKIE", {});</script>', [{'action':'COOKIE','params':{}}]),
        ('CUSTOM', '<script>lab.sequence([{"action":"DOM","params":{"text":"Demo"}},{"action":"COOKIE","params":{}},{"method":"GET","params":{}}]);</script>',
         [{'action':'DOM','params':{'text':'Demo'}},{'action':'COOKIE','params':{}},{'method':'GET','params':{}}]),
    ):
        saved = call('TN04', kind + ' save', 'POST', 'xss/payloads/', 201, {'source': source},
                     check=lambda r: r['data']['ops'] == expected_ops)
        for viewer, httponly in (('guest', 0), ('victim_demo', 0), ('victim_demo', 1), ('lab_admin', 0), ('lab_admin', 1)):
            for mode in ('vulnerable', 'escaped'):
                response = call('TN04', f'{kind} render {viewer} {httponly} {mode}', 'GET',
                                f'xss/render/{saved["data"]["id"]}/?mode={mode}&run=verification_12345678&viewer={viewer}&httponly={httponly}', 200)
                policy = response['headers'].get('Content-Security-Policy', '')
                visible = kind in ('COOKIE', 'CUSTOM') and mode == 'vulnerable' and viewer != 'guest' and not httponly
                rows[-1]['passed'] &= ('sandbox allow-scripts;' in policy and 'allow-same-origin' not in policy and "connect-src 'none'" in policy
                                       and (b'sessionid=' in response['raw']) == visible and xss_snapshot() == before and db_snapshot() == crud_before)
                rows[-1]['note'] = 'Render fixture, CSP, and DB isolation; not browser execution'
    for bad in ('<script>lab.demo("COOKIE", {"url":"/bad"});</script>',
                '<script>lab.sequence([{"method":"DOM","params":{"text":"Demo"}}]);</script>'):
        call('TN04', 'Invalid local action', 'POST', 'xss/payloads/', 400, {'source': bad})
        rows[-1]['passed'] &= xss_snapshot() == before
    call('TN04', 'V2 invalid source', 'POST', 'xss/payloads/', 400, {'source': 'not a Lab payload'})
    call('TN04', 'V2 data list', 'GET', 'xss/data/', 200)
    admin = {'Authorization': 'Bearer xss-admin-demo'}
    user = {'Authorization': 'Bearer xss-user-demo'}
    call('TN04', 'Guest POST denied', 'POST', 'xss/data/', 401, {'name': 'Denied', 'quantity': 1})
    rows[-1]['passed'] &= xss_snapshot() == before
    call('TN04', 'User DELETE denied', 'DELETE', 'xss/data/?all=true', 403, headers=user)
    rows[-1]['passed'] &= xss_snapshot() == before
    call('TN04', 'Invalid XSS identity', 'GET', 'xss/data/', 401, headers={'Authorization': 'Bearer invalid'})
    first = call('TN04', 'V2 data POST first', 'POST', 'xss/data/', 201, {'name': 'Fixture A', 'quantity': 3}, headers=user)['data']['id']
    second = call('TN04', 'V2 data POST second', 'POST', 'xss/data/', 201, {'name': 'Fixture B', 'quantity': 4}, headers=admin)['data']['id']
    rows[-1]['passed'] &= first != second and len(xss_snapshot()) == len(before) + 2
    call('TN04', 'V2 data PUT', 'PUT', 'xss/data/', 200, {'id': first, 'name': 'Fixture changed', 'quantity': 7},
         headers=user, check=lambda r: r['data']['name'] == 'Fixture changed' and r['data']['quantity'] == 7)
    call('TN04', 'V2 data PATCH', 'PATCH', 'xss/data/', 200, {'id': first, 'quantity': 8},
         headers=user, check=lambda r: r['data']['name'] == 'Fixture changed' and r['data']['quantity'] == 8)
    call('TN04', 'V2 data GET id', 'GET', f'xss/data/?id={first}', 200, check=lambda r: r['data']['quantity'] == 8)
    call('TN04', 'V2 data delete list', 'DELETE', f'xss/data/?ids={first},{second}', 200, headers=admin, check=lambda r: r['data']['deleted'] == 2)
    rows[-1]['passed'] &= xss_snapshot() == before
    call('TN04', 'V2 data delete all', 'DELETE', 'xss/data/?all=true', 200, headers=admin)
    rows[-1]['passed'] &= not xss_snapshot()
    call('TN04', 'V2 data reset', 'POST', 'xss/data/reset/', 200, {'confirm': True},
         headers=admin, check=lambda r: len(r['data']['items']) == 3)
    rows[-1]['passed'] &= len(xss_snapshot()) == 3 and db_snapshot() == crud_before
    call('TN04', 'V2 payload survives reset', 'GET', 'xss/payloads/', 200,
         check=lambda r: any(p['id'] == payload_id for p in r['data']['payloads']))


failure = None
try:
    for suite in (tn01, tn02, tn03, tn04):
        suite()
except Exception as error:
    failure = str(error)
    print('ERROR:', failure)
finally:
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=['group', 'case', 'method', 'path', 'expected', 'actual', 'passed', 'latency_ms', 'raw_body_bytes', 'decoded_bytes', 'note'])
        writer.writeheader()
        writer.writerows(rows)
    print(f'{sum(r["passed"] for r in rows)}/{len(rows)} PASS; output: {output}')
raise SystemExit(1 if failure or any(not r['passed'] for r in rows) else 0)

