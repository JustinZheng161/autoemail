#!/usr/bin/env python3
"""Generate a read-only report from a local AutoEmail SQLite database."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import re
import sqlite3
import stat


def fixed_offset(value):
    if not re.fullmatch(r'[+-](?:[01]\d|2[0-3]):[0-5]\d', value):
        raise argparse.ArgumentTypeError('请使用固定偏移量，例如 +08:00')
    hours, minutes = map(int, value[1:].split(':'))
    direction = -1 if value[0] == '-' else 1
    return timezone(direction * timedelta(hours=hours, minutes=minutes))


def iso_timestamp(value, default_tz=None):
    """Parse stored offset-aware timestamps without losing microseconds."""
    if not isinstance(value, str) or len(value) < 19:
        raise ValueError('需要 ISO 日期和时间')
    ts = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if ts.tzinfo is None:
        if default_tz is None:
            raise ValueError('起止时间须包含时区偏移量或 Z')
        ts = ts.replace(tzinfo=default_tz)
    return ts.astimezone(timezone.utc)


def label(value):
    return str(value) if value not in (None, '') else '未标注'


def inspect_snapshot(db):
    """Identify a frozen, standalone SQLite export before opening it."""
    message = '请使用独立的离线 SQLite 副本（journal_mode=DELETE），不要直接读取运行中的库'
    with db.open('rb') as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError('数据库路径必须指向一个普通文件')
        header = handle.read(100)
    if len(header) < 100 or header[:16] != b'SQLite format 3\0':
        raise ValueError('数据库不是有效的 SQLite 文件')
    # A WAL-format main file by itself can be an incomplete copy of a live
    # database. Never interpret it as a standalone snapshot.
    if header[18:20] != b'\x01\x01':
        raise ValueError(message)
    for suffix in ('-wal', '-shm', '-journal'):
        sidecar = db.with_name(db.name + suffix)
        try:
            sidecar.lstat()
        except FileNotFoundError:
            continue
        raise ValueError(message)
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def make_report(db, start, end, naive_tz=timezone.utc, include_details=False):
    """Count only [start, end); never update this snapshot."""
    columns = "id, received_at, sender, category, priority, status"
    if include_details:
        columns += ", subject"
    db = db.resolve(strict=True)
    if not db.is_file():
        raise ValueError('数据库路径必须指向一个普通文件')
    fingerprint = inspect_snapshot(db)
    senders, categories, statuses = Counter(), Counter(), Counter()
    important, invalid, total = [], 0, 0
    # SQLite may create WAL/SHM sidecars with mode=ro alone. immutable=1 is
    # appropriate only under the standalone, frozen-input contract above.
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro&immutable=1', uri=True)) as connection:
        connection.execute('PRAGMA query_only = ON')
        for row in connection.execute(f'SELECT {columns} FROM emails'):
            eid, raw_ts, sender, category, priority, status, *details = row
            try:
                received = iso_timestamp(raw_ts, naive_tz)
            except (ValueError, OverflowError):
                invalid += 1
                continue
            if not start <= received < end:
                continue
            total += 1
            categories[label(category)] += 1
            statuses[label(status)] += 1
            if include_details:
                senders[label(sender)] += 1
                if priority == 'high':
                    item = (received, eid, label(details[0]), label(sender))
                    important.append(item)
                    important.sort(reverse=True)
                    del important[10:]
    if inspect_snapshot(db) != fingerprint:
        raise ValueError('统计期间数据库发生变化，未生成报告；请使用独立的离线副本')
    report = {
        'start_utc': start.isoformat(), 'end_utc': end.isoformat(),
        'total': total, 'unread': statuses['unread'],
        'processed_including_replied': statuses['processed'] + statuses['replied'],
        'replied': statuses['replied'], 'invalid_dates_in_database': invalid,
        'categories': dict(sorted(categories.items())),
    }
    if include_details:
        report['top_senders'] = [
            {'sender': who, 'count': count}
            for who, count in sorted(senders.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        ]
        report['important'] = [
            {'id': eid, 'subject': subject, 'sender': sender, 'received_utc': received.isoformat()}
            for received, eid, subject, sender in important
        ]
    return report


def make_html(report):
    def table(name, headers, rows):
        headings = ''.join(f'<th scope="col">{escape(v)}</th>' for v in headers)
        body = ''.join(
            '<tr>' + ''.join(f'<td>{escape(str(v))}</td>' for v in row) + '</tr>'
            for row in rows
        )
        return f'<table><caption>{name}</caption><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table>'

    stats = [
        ('总数', report['total']), ('未读', report['unread']),
        ('已处理（含已回复）', report['processed_including_replied']),
        ('已回复', report['replied']),
        ('库中日期无效、未计入任何区间', report['invalid_dates_in_database']),
    ]
    sections = table('处理情况', ['指标', '数量'], stats)
    sections += table('分类分布', ['分类', '数量'], report['categories'].items())
    if 'important' in report:
        sections += table('发件人统计', ['发件人', '数量'],
                          ((r['sender'], r['count']) for r in report['top_senders']))
        sections += table('重要邮件', ['主题', '发件人', '收到时间（UTC）'],
                          ((r['subject'], r['sender'], r['received_utc']) for r in report['important']))
    start, end = escape(report['start_utc']), escape(report['end_utc'])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>离线邮件统计</title>
<style>
body {{ max-width: 52rem; padding: 0 1rem; margin: 1rem auto; font: 1rem/1.5 system-ui, sans-serif; color: #17212b; }}
table {{ border-collapse: collapse; width: 100%; table-layout: fixed; margin: 1.5rem 0; }}
caption {{ text-align: left; font-weight: bold; margin-bottom: .3rem; }}
th, td {{ text-align: left; overflow-wrap: anywhere; padding: .4rem; border-bottom: 1px solid #a8b6c3; }}
th {{ background: #eaf1f6; }}
</style>
</head>
<body><main>
<h1>离线邮件统计</h1>
<p>UTC：{start} 至 {end}（不含结束时间）</p>
{sections}
</main></body></html>"""


def main(argv=None):
    parser = argparse.ArgumentParser(description='离线读取本地 SQLite 邮件统计，不连接邮箱或 AI 服务。')
    parser.add_argument('database', type=Path)
    parser.add_argument('--start', required=True, help='含时区的 ISO 8601 起始时间（含）')
    parser.add_argument('--end', required=True, help='含时区的 ISO 8601 结束时间（不含）')
    parser.add_argument('--naive-offset', type=fixed_offset, default=timezone.utc,
                        help='旧数据无时区字段时解释为该固定偏移量，默认为 UTC')
    parser.add_argument('--include-details', action='store_true',
                        help='同时输出发件人和重要邮件主题；这些信息可能是私密的')
    parser.add_argument('--format', choices=('json', 'html'), default='json')
    args = parser.parse_args(argv)
    try:
        start, end = iso_timestamp(args.start), iso_timestamp(args.end)
        if start >= end:
            raise ValueError('起始时间必须早于结束时间')
        report = make_report(args.database, start, end, args.naive_offset, args.include_details)
    except (ValueError, OSError, OverflowError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(make_html(report) if args.format == 'html' else json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
