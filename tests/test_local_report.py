"""Exercise only the real offline reporting CLI against invented local mail."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'report_local.py'
DUMMY_SCHEMA = '''
CREATE TABLE emails (
   id INTEGER PRIMARY KEY, received_at TIMESTAMP, sender TEXT NOT NULL,
   category TEXT, priority TEXT, status TEXT, subject TEXT, body TEXT
)
'''


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / 'fixture ?%.db'
        with sqlite3.connect(self.db) as c:
            c.execute(DUMMY_SCHEMA)
            rows = [
                ('2026-12-01T00:00:00+08:00', 'a@example.invalid', '项目 & 进度', 'high', 'unread', '评审 <初稿>'),
                ('2026-11-30T16:00:01Z', 'a@example.invalid', '项目 & 进度', 'normal', 'processed', '已处理'),
                ('2026-12-01T00:00:00+00:00', 'b@example.invalid', None, 'normal', 'replied', '已回复'),
                ('2026-12-01T15:59:59.999999Z', 'b@example.invalid', '项目 & 进度', 'high', 'unread', '结束前'),
                ('2026-12-02T00:00:00+08:00', 'c@example.invalid', '外部', 'high', 'unread', '结束边界'),
                ('2026-11-30T15:59:59.999999Z', 'c@example.invalid', '外部', 'high', 'unread', '开始前'),
                ('无效日期', 'd@example.invalid', '外部', 'high', 'unread', '日期缺失'),
                ('2026-12-01 18:00:00', 'd@example.invalid', '旧记录', 'normal', 'unread', '旧时区'),
            ]
            c.executemany('''
INSERT INTO emails (received_at, sender, category, priority, status, subject, body)
VALUES (?, ?, ?, ?, ?, ?, '仅用于测试，不应输出')
''', rows)

    def invoke(self, *options, database=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(database or self.db),
             '--start', '2026-12-01T00:00:00+08:00',
             '--end', '2026-12-02T00:00:00+08:00', *options],
            timeout=8, text=True, capture_output=True)

    def test_default_period_is_exact_and_does_not_disclose_details(self):
        before = hashlib.sha256(self.db.read_bytes()).hexdigest()
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report['total'], report['unread'], report['replied']), (4, 2, 1))
        self.assertEqual(report['processed_including_replied'], 2)
        self.assertEqual(report['categories'], {'未标注': 1, '项目 & 进度': 3})
        self.assertEqual(report['invalid_dates_in_database'], 1)
        self.assertNotIn('@', result.stdout)
        self.assertNotIn('评审', result.stdout)
        self.assertEqual(hashlib.sha256(self.db.read_bytes()).hexdigest(), before)

    def test_details_are_windowed_and_html_displays_literal_brackets(self):
        result = self.invoke('--include-details', '--naive-offset', '+08:00')
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['total'], 5)
        self.assertEqual(report['top_senders'][0], {'sender': 'a@example.invalid', 'count': 2})
        self.assertEqual([m['subject'] for m in report['important']], ['结束前', '评审 <初稿>'])
        html = self.invoke('--include-details', '--format', 'html')
        self.assertEqual(html.returncode, 0, html.stderr)
        self.assertIn('评审 &lt;初稿&gt;', html.stdout)
        self.assertNotIn('评审 <初稿>', html.stdout)
        self.assertNotIn('结束边界', html.stdout)
        self.assertNotIn('仅用于测试，不应输出', html.stdout)

    def test_errors_do_not_create_inputs_or_print_a_partial_report(self):
        missing = self.db.with_name('missing.sqlite')
        result = self.invoke(database=missing)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(missing.exists())
        self.assertEqual(result.stdout, '')
        result = self.invoke('--end', '2026-11-30T00:00:00+08:00')
        self.assertEqual(result.returncode, 2)
        self.assertIn('起始时间必须早于', result.stderr)


if __name__ == '__main__':
    unittest.main()
