#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build complete civil-year work/rest calendars from pinned holiday-cn snapshots."""
from datetime import date, timedelta
import hashlib
import html
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('元旦', '春节', '清明', '劳动', '端午', '中秋', '国庆')
LABELS = {'workday': '工作日', 'weekend': '周末', 'holiday': '放假', 'makeup_workday': '补班'}


def expand_year(source, snapshot, merged=None):
    year = source['year']
    if type(year) is not int or not 2000 <= year <= 2100:
        raise ValueError('Invalid year')
    papers = source.get('papers', [])
    if not papers or any(not (urlparse(p).hostname or '').endswith('gov.cn') for p in papers):
        raise ValueError('Official government notice links are required')
    exceptions = {}
    off_names = []
    for row in source['days']:
        day = date.fromisoformat(row['date'])
        if day in exceptions:
            raise ValueError('Duplicate date')
        if day.year != year and not (day.year == year-1 and day.month == 12) and not (day.year == year+1 and day.month == 1):
            raise ValueError('Date outside the adjacent New Year boundary')
        if type(row['isOffDay']) is not bool or not row['name']:
            raise ValueError('Invalid work/rest entry')
        if not row['isOffDay'] and day.weekday() < 5:
            raise ValueError('A makeup day must be a weekend')
        exceptions[day] = row
        if row['isOffDay']:
            off_names.append(row['name'])
    if not all(any(name in title for title in off_names) for name in NAMES):
        raise ValueError('Incomplete annual holiday schedule')
    if merged is not None:
        exceptions = merged
    days = []
    day = date(year, 1, 1)
    while day.year == year:
        override = exceptions.get(day)
        if override:
            work = not override['isOffDay']
            kind = 'makeup_workday' if work else 'holiday'
            name = override['name']
        else:
            work = day.weekday() < 5
            kind = 'workday' if work else 'weekend'
            name = ''
        days.append({'date': day.isoformat(), 'weekday': day.isoweekday(), 'type': kind,
                     'name': name, 'isWorkday': work, 'isOffDay': not work})
        day += timedelta(days=1)
    return {'schemaVersion': 1, 'year': year, 'complete': True,
            'startDate': f'{year}-01-01', 'endDate': f'{year}-12-31',
            'updatedAt': snapshot['fetchedAt'],
            'sources': {'notices': papers, 'mirror': snapshot['repository'],
                        'mirrorCommit': snapshot['commit']}, 'days': days}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n',
                    encoding='utf-8', newline='\n')


def build(root=ROOT):
    snapshot = json.loads((root / 'sources/snapshot.json').read_text(encoding='utf-8'))
    annual, table, manifest = {}, [], {}
    merged, references = {}, {}
    for source_year in sorted(snapshot['years']):
        raw = json.loads((root / f'sources/{source_year}.json').read_text(encoding='utf-8'))
        expand_year(raw, snapshot)
        for row in raw['days']:
            day = date.fromisoformat(row['date'])
            existing = merged.get(day)
            if existing and existing['isOffDay'] != row['isOffDay']:
                raise ValueError(f'Conflicting source snapshots on {day}')
            merged[day] = row
            references.setdefault(day.year, set()).update(raw['papers'])
    for year in sorted(snapshot['years']):
        source = json.loads((root / f'sources/{year}.json').read_text(encoding='utf-8'))
        if source['year'] != year:
            raise ValueError('Snapshot year mismatch')
        value = expand_year(source, snapshot, merged)
        value['sources']['notices'] = sorted(set(source['papers']) | references.get(year, set()))
        annual[str(year)] = value
        path = root / f'{year}.json'
        write_json(path, value)
        lines = ['date\tweekday\tisWorkday\ttype\tname']
        for row in value['days']:
            lines.append(f"{row['date']}\t{row['weekday']}\t{str(row['isWorkday']).lower()}\t{row['type']}\t{row['name'] or '-'}")
        (root / f'{year}.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8', newline=chr(10))
        count = sum(row['type'] == 'holiday' for row in value['days'])
        makeup = sum(row['type'] == 'makeup_workday' for row in value['days'])
        manifest[str(year)] = {'complete': True, 'dayCount': len(value['days']),
                               'holidayCount': count, 'makeupWorkdayCount': makeup,
                               'json': f'{year}.json', 'text': f'{year}.txt',
                               'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        table.append(f'<tr><td>{year}</td><td>{len(value["days"])}</td><td>{count}</td>'
                     f'<td>{makeup}</td><td><a href="{year}.json">JSON</a> · '
                     f'<a href="{year}.txt">纯文本</a></td></tr>')
    years = sorted(int(y) for y in annual)
    write_json(root / 'index.json', {'schemaVersion': 1, 'updatedAt': snapshot['fetchedAt'],
               'availableYears': years, 'years': manifest, 'allYears': 'all.json',
               'weekdayConvention': 'ISO-8601: Monday=1, Sunday=7'})
    write_json(root / 'all.json', {'schemaVersion': 1, 'years': annual})
    title = f'节假日与工作日 · {years[0]}–{years[-1]}'
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>@@TITLE@@</title><style>
:root{font:16px/1.7 system-ui,sans-serif;color-scheme:light dark}body{max-width:850px;margin:3rem auto;padding:0 1rem}
h1{font-size:1.8rem}a{color:#3987db}table{border-collapse:collapse;width:100%}th,td{padding:.6rem;text-align:left;border-bottom:1px solid #8885}
code,pre{background:#8882;border-radius:.3rem}pre{padding:1rem;overflow:auto}footer{margin-top:2rem;font-size:.9rem}
</style><main><h1>@@TITLE@@</h1>
<p>逐日提供周末、法定放假和调休补班。每年 JSON 包含完整 365／366 天，不需要从空缺日期猜测是否工作日。</p>
<p>当前发布 2021–2027 年：过去五年、2026 年和下一年。按周一至周五及国务院统一安排，单位自定义轮班另行处理。</p>
<p><a href="index.json">年度索引</a> · <a href="all.json">所有年度 JSON</a> · <a href="https://github.com/ying-zhang/cn_holidays">源码与数据来源</a></p>
<table><thead><tr><th>年份</th><th>全年天数</th><th>放假标记</th><th>补班天数</th><th>下载</th></tr></thead><tbody>@@ROWS@@</tbody></table>
<h2>读取方式</h2><pre>const data = await fetch('./2026.json').then(r =&gt; r.json());
if (!data.complete) throw new Error('年度数据不完整');
const day = data.days.find(d =&gt; d.date === '2026-01-04');
// day.isWorkday === true；type === 'makeup_workday'</pre>
<p><code>weekday</code> 为 ISO 星期数：周一 1、周日 7。<code>isWorkday</code> 可直接用于工作日判定。
<code>type</code> 区分 workday（平日）、weekend（普通周末）、holiday（放假）和 makeup_workday（补班）。</p>
<footer>依据国务院通知，由 NateScarlet/holiday-cn 整理；本站保留来源链接及固定快照。最后核对：@@UPDATED@@。<a href="LICENSE">MIT 许可</a></footer></main></html>'''
    page = page.replace('@@TITLE@@', html.escape(title)).replace('@@ROWS@@', ''.join(table))
    page = page.replace('@@UPDATED@@', html.escape(snapshot['fetchedAt']))
    (root / 'index.html').write_text(page, encoding='utf-8', newline=chr(10))
    (root / '.nojekyll').write_text('', encoding='ascii')
    return annual


if __name__ == '__main__':
    result = build()
    print(f"Built {len(result)} years, {sum(len(v['days']) for v in result.values())} civil dates")
