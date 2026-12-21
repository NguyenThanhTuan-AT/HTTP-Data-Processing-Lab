from collections import Counter
from html.parser import HTMLParser

from django.test import TestCase


class WorkspaceParser(HTMLParser):
    void = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
            'link', 'meta', 'param', 'source', 'track', 'wbr'}

    def __init__(self):
        super().__init__()
        self.stack = []
        self.ids = Counter()
        self.parents = {}

    def handle_starttag(self, tag, attrs):
        identifier = dict(attrs).get('id')
        if identifier:
            self.ids[identifier] += 1
            self.parents[identifier] = [item[1] for item in self.stack]
        if tag not in self.void:
            self.stack.append((tag, identifier))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                self.stack = self.stack[:index]
                break


class SharedInspectorLayoutTests(TestCase):
    def test_one_inspector_for_all_experiment_pages(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        parser = WorkspaceParser()
        parser.feed(response.content.decode('utf-8'))
        self.assertTrue(all(count == 1 for count in parser.ids.values()))
        for identifier in ('workbench', 'tn02', 'tn03', 'tn04', 'xss-lab', 'inspector-host'):
            self.assertIn('lab-workspace', parser.parents[identifier])
        self.assertContains(response, 'id="inspector-fab"')
        self.assertContains(response, 'id="inspector-resize-nw"')
        self.assertContains(response, 'id="raw-http-toggle"')
        self.assertContains(response, 'id="xss-divider" class="xss-divider" role="separator"')
        self.assertContains(response, 'aria-orientation="vertical"')
        self.assertContains(response, 'id="crud-items-panel"')
        self.assertContains(response, 'id="gzip-req-section"')
        for identifier in ('metrics', 'request-view', 'response-headers', 'response-body',
                           'pretty-json', 'raw-http-toggle', 'response-note', 'response-body-title'):
            self.assertEqual(parser.ids[identifier], 1)
            self.assertIn('http-inspector', parser.parents[identifier])
        self.assertNotIn('lab-workspace', parser.parents['overview'])
        self.assertNotIn('lab-workspace', parser.parents['journal'])

    def test_usage_has_experiment_and_maintenance_guides(self):
        response = self.client.get('/')
        for text in ('Hướng dẫn sử dụng', 'Giới hạn yêu cầu', 'Stored XSS',
                     'id="guide-maintenance"', 'python manage.py lab logs all',
                     'python manage.py lab crud reset',
                     'Move-Item -LiteralPath', 'python manage.py migrate'):
            self.assertContains(response, text)
        parser = WorkspaceParser()
        parser.feed(response.content.decode('utf-8'))
        self.assertIn('usage', parser.parents['guide-maintenance'])

    def test_compact_sidebar_icons_theme_and_clean_copy(self):
        response = self.client.get('/')
        html = response.content.decode('utf-8')
        self.assertTrue(html.startswith('<!doctype html>'))
        self.assertContains(response, 'id="sidebar-toggle"')
        self.assertContains(response, 'data-page="usage"')
        self.assertContains(response, 'href="#journal"')
        self.assertNotIn('LOCALHOST · DỮ LIỆU GIẢ', html)
        self.assertNotIn('Chỉ dùng dữ liệu giả trên localhost.', html)
        self.assertIn('<aside', html)
        aside_html = html.split('<aside', 1)[1].split('</aside>', 1)[0]
        self.assertIn('id="theme"', aside_html)
        self.assertIn('id="inspector-toggle"', aside_html)
        self.assertIn('data-page="xss-lab"', aside_html)
        self.assertGreaterEqual(aside_html.count('<svg '), 10)
        self.assertContains(response, 'id="xss-viewer"')
        self.assertContains(response, 'id="xss-httponly"')
        self.assertContains(response, 'id="xss-tab-summary"')
        self.assertContains(response, 'id="xss-tab-history"')
