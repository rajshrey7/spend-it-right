"""Aggregate-only engagement audit of verified development post positions."""
import gzip
import json
import sqlite3
from collections import Counter
from datetime import date, timedelta
from itertools import islice
from pathlib import Path

from src.audit.auditor import dates, load_histories
from src.ingest.view_parser import decode, normalize
from src.intel import lag


def positions():
    histories, _, end = load_histories()
    if len(histories) != 1350 or end != date(2019, 7, 8) or lag != 7:
        raise ValueError("Unexpected development cohort")
    # The structural index was built on pre-cutoff records. Only look up
    # exact keys already present in the verified development projection.
    keys = sorted((key, channel, d.isoformat()) for channel, rows in histories.items()
                  for d, key, *_ in rows)
    del histories
    db = sqlite3.connect('file:artifacts/structure.sqlite?mode=ro&immutable=1', uri=True)
    try:
        db.execute("pragma cache_size=-131072")
        query = "select line from outcomes where id=? and ch=? and d=?"
        selected = []
        for item in keys:
            line, = db.execute(query, item).fetchone()
            selected.append((line, *item))
        return sorted(selected)
    finally:
        db.close()


def audit():
    selected = positions()
    print("Authorized post count", len(selected), flush=True)
    counts = Counter()
    crawls = Counter()
    previous = 0
    source = Path('C:/spend-it-right/data/yt_metadata_en.jsonl.gz')
    if source.stat().st_size != 13636127630:
        raise ValueError("Archive size changed")
    with gzip.open(source, 'rb') as archive:
        for i, (line, key, channel, uploaded) in enumerate(selected, 1):
            if line <= previous or uploaded >= '2019-07-08':
                raise ValueError("Invalid development position")
            # Gzip is sequential. Skip to the authorized line before JSON decoding.
            raw = next(islice(archive, line - previous - 1, None))
            previous = line
            if key.encode() not in raw or channel.encode() not in raw:
                raise ValueError("Archive position mismatch")
            post = decode(raw)
            if (post['display_id'], post['channel_id'], post['upload_date'][:10]) != (key, channel, uploaded):
                raise ValueError("Development key mismatch")
            crawl = date.fromisoformat(post['crawl_date'][:10])
            crawls[crawl] += 1
            for field in ('like_count', 'dislike_count'):
                value, reason = normalize(post.get(field))
                counts[field + '_' + reason] += 1
                if value is not None:
                    counts[field + '_zero'] += int(value == 0)
                    counts[field + '_by_day7'] += int(crawl <= date.fromisoformat(uploaded) + timedelta(days=lag))
                    counts[field + '_before_audit'] += int(crawl < dates[-1])
            if i % 100000 == 0:
                print("Checked", i, flush=True)
    print(json.dumps(dict(counts, posts=len(selected), first=str(min(crawls)), last=str(max(crawls)))))


if __name__ == '__main__':
    audit()
