#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Refresh a pinned upstream snapshot using GitHub CLI, validating before replacing files."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

from build_site import expand_year

ROOT = Path(__file__).resolve().parents[1]


def api(path):
    return subprocess.check_output(['gh', 'api', path])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start-year', type=int, default=2021)
    parser.add_argument('--end-year', type=int, default=2027)
    args = parser.parse_args()
    if not 2000 <= args.start_year <= args.end_year <= 2100:
        raise ValueError('Invalid year range')
    commit = json.loads(api('repos/NateScarlet/holiday-cn/commits/master'))['sha']
    snapshot = {'repository': 'https://github.com/NateScarlet/holiday-cn', 'commit': commit,
                'fetchedAt': datetime.now(timezone.utc).isoformat(),
                'years': list(range(args.start_year, args.end_year+1))}

    def fetch(year):
        record = json.loads(api(f'repos/NateScarlet/holiday-cn/contents/{year}.json?ref={commit}'))
        raw = base64.b64decode(record['content'])
        parsed = json.loads(raw)
        if parsed['year'] != year:
            raise ValueError('Source year mismatch')
        expand_year(parsed, snapshot)
        return year, raw

    # A missing next-year file causes the whole refresh to fail before replacing any snapshot.
    with ThreadPoolExecutor(max_workers=4) as pool:
        fetched = list(pool.map(fetch, snapshot['years']))
    for year, raw in fetched:
        (ROOT / f'sources/{year}.json').write_bytes(raw)
    (ROOT / 'sources/snapshot.json').write_text(json.dumps(snapshot, indent=2) + '\n', encoding='utf-8')
    print(f"Validated {len(fetched)} years at upstream commit {commit}; run build_site.py next")


if __name__ == '__main__':
    main()
