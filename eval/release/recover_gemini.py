"""Resume only the interrupted historical Gemini comparison. Never call the final runner.

Requires separate recovery approval covering title review, archive filtering and
potentially billable retries. Run interactively from the repository root. All
private inputs, checkpoints and outputs stay in the original lead's journal.
"""
import errno
import gzip
import json
import os
import re
import socket
import sqlite3
import statistics
import sys
import time
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError, URLError

from eval.release import gate, paired
from eval.release.gate import checksum, need
from eval.release.pacing import BACKOFF, MIN_INTERVAL, retry_after
from eval.release.projection import verified

MODEL = 'gemini-3.1-flash-lite'
# Pin the six original journal entries including the two result hashes, ordered
# IDs, first request and timeout. New audit entries never replace this prefix.
PREFIX = 'd61e2b4293c91721c7854b99848263b3017933e0aa732cce8e5f3cb4b427e81e'
SCHEMA = {'type': 'OBJECT', 'properties': {'views': {'type': 'INTEGER'}}, 'required': ['views']}


def encoded(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False).encode()


def audit(vault, **data):
    with (vault/'private.jsonl').open('ab') as f:
        f.write(encoded(dict(kind='gemini_recovery', data=dict(time=time.time(), **data))) + b'\n')
        f.flush()
        os.fsync(f.fileno())


def original_events(vault):
    lines = (vault/'private.jsonl').read_bytes().splitlines(keepends=True)
    need(checksum(b''.join(lines[:6])) == PREFIX, 'Original release evidence changed')
    events = list(map(json.loads, lines))
    need(all(e['kind'] == 'gemini_recovery' for e in events[6:]), 'Unexpected release activity')
    return events


def saved(vault):
    events = original_events(vault)
    inputs, intel, local, locked, first, abort = [e['data'] for e in events[:6]]
    ids = locked['ids']
    policy = dict(json.loads(Path('config/release_policy.json').read_bytes()), model=MODEL)
    # The signed-off name is part of the immutable six-event journal prefix.
    # All other policy fields must still match the local configuration.
    need(policy['tag'] == gate.TAG, 'Unexpected local policy tag')
    policy['tag'] = inputs['policy']['tag']
    need(policy == inputs['policy'], 'Policy drift')
    need(len(ids) == len(set(ids)) == 200 and first['post'] == abort['post'] == ids[0]
         and abort['kind'] == 'TimeoutError' and first['model'] == MODEL, 'Wrong attempt')
    verified(vault/'intel.json', intel)
    verified(vault/'local.json', local)
    # The frozen writer used a flat hash -> [quantiles, observed] mapping.
    # Index keys for history membership, decode predictions only for locked IDs.
    text = (vault/'intel.json').read_text(encoding='utf8')
    offsets = {m[1]: m.end() for m in re.finditer(r'"([a-f0-9]{64})":\s*', text)}
    need(set(ids) <= offsets.keys(), 'Missing saved predictions')
    decoder = json.JSONDecoder()
    cases = {k: decoder.raw_decode(text, offsets[k])[0] for k in ids}
    return policy, cases, offsets.keys(), first, abort, [e['data'] for e in events[6:]]


def filtered(path, field, accepts, policy):
    """Gzip has no random access. Discard nonmatching lines before parsing rows."""
    from src.ingest.view_parser import decode, whole
    pattern = re.compile(rb'"' + field.encode() + rb'"\s*:\s*"([\w-]+)"')
    with gzip.open(path, 'rb') as stream:
        for line in stream:
            match = pattern.search(line)
            if not match or not accepts(match[1]):
                continue
            try:
                r = decode(line)
                if r[field].encode() != match[1]:
                    continue
                day = date.fromisoformat(r['upload_date'][:10])
                if policy['start'] <= str(day) <= policy['end']:
                    yield r['channel_id'], day, r['display_id'], whole(r.get('view_count')), r['title']
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                continue


def recover_inputs(archive, posts, policy, cases, eligible):
    """No redraw. Recover the locked titles and only their ten visible predecessors."""
    from src.ingest.storage import pq
    targets, limits, history = {}, {}, {}
    print('Filtering source for locked IDs. This can take several minutes.', flush=True)
    for ch, day, key, count, title in filtered(archive, 'display_id', lambda b: checksum(b) in cases, policy):
        post = checksum(key.encode())
        if post in targets:
            continue
        need(count == cases[post][1] and isinstance(title, str) and title.strip(), 'Source mismatch')
        targets[post] = (ch, day, title.strip())
        cutoff = day - timedelta(days=policy['lag'])
        limits.setdefault(ch, {})[post] = cutoff
        history[post] = []
    need(targets.keys() == cases.keys(), 'Incomplete locked sample')

    def consider(ch, day, key, count):
        for post, end in limits[ch].items():
            if day <= end:
                rows = history[post]
                rows.append((day, key, count))
                rows.sort()
                del rows[:-10]

    # No held-out roster read. paired.sample always emits seen first, then unseen.
    prior = pq.read_table(posts, columns=['ch', 'd', 'id', 'views'],
                          filters=[('ch', 'in', list(limits))])
    at_start = Counter()
    visible = date.fromisoformat(policy['start']) - timedelta(days=policy['lag'])
    for ch, d, key, v in zip(*(c.to_pylist() for c in prior.columns)):
        need(d < policy['start'] and paired.integer(v), 'Invalid prior row')
        at_start[ch] += date.fromisoformat(d) <= visible
        consider(ch, date.fromisoformat(d), key, v)
    del prior
    # With ten visible posts at the start, every usable later predecessor
    # must have a key in the saved eligible inventory. No target is added early.
    need(all(at_start[ch] >= 10 for ch in limits), 'Insufficient prior history')
    channels = {ch.encode() for ch in limits}
    known = set()
    print('Filtering visible predecessors for the locked sample.', flush=True)
    for ch, day, key, count, title in filtered(archive, 'channel_id', channels.__contains__, policy):
        if not isinstance(key, str) or key in known or checksum(key.encode()) not in eligible:
            continue
        known.add(key)
        need(paired.integer(count) and isinstance(title, str) and title.strip(), 'History mismatch')
        consider(ch, day, key, count)
    # Preserve np.unique's creator ordering for the paired bootstrap without
    # persisting channel names or sending them to the provider.
    order = {ch: i for i, ch in enumerate(sorted(limits))}
    for post in cases:
        ch, day, title = targets[post]
        yield dict(post=post, creator=order[ch], date=str(day), caption=title,
                   history=[v for _, _, v in history[post]])


def review(rows, first, policy):
    reviewed = []
    for i, row in enumerate(rows, 1):
        if i == 1:
            original = json.loads(first['prompt'].split('\n', 1)[1])
            row['caption'] = original['caption']
            need(prompt(row, policy) == first['prompt'], 'First prompt reconstruction failed')
            print('Check the possible creator handle. Redact it or explicitly confirm the caption.')
        try:
            default = paired.scrub(re.sub(r'\d{7,}', ' ', row['caption']))
        except PermissionError:
            default = ''
        print(f'[{i}/200]', ascii(default))
        if i == 1:
            answer = input('Type CONFIRM or enter the redacted caption: ')
            need(answer.strip(), 'Explicit review required')
            row['caption'] = paired.scrub(default if answer == 'CONFIRM' else answer)
        else:
            row['caption'] = paired.scrub(input('Enter approves, or type redacted caption: ') or default)
        reviewed.append(row)
    return reviewed


def history(row):
    return [dict(visible_views=v) for v in row['history']]


def prompt(row, policy):
    return paired.prompt_for(row, history(row), policy)


def transient(exc):
    if isinstance(exc, HTTPError):
        return exc.code in (408, 429, 500, 502, 503, 504)
    if isinstance(exc, URLError):
        exc = exc.reason
    return isinstance(exc, (TimeoutError, ConnectionError, IncompleteRead)) or (
        isinstance(exc, OSError) and exc.errno in
        (socket.EAI_AGAIN, errno.ENETDOWN, errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ETIMEDOUT))


def confirm_run():
    while True:
        answer = input('Type RUN ONCE to confirm Gemini recovery: ')
        if answer.strip():
            need(answer == 'RUN ONCE', 'Cancelled')
            return


def validate_sample(rows, locked, *, reviewed):
    need(len(locked) == len(set(locked)) == 200 and [r['post'] for r in rows] == locked,
         'Cached posts differ from the ordered release lock')
    need(all(len(r['history']) == 10 and all(map(paired.integer, r['history'])) and
             (not reviewed or paired.scrub(r['caption']) == r['caption']) for r in rows),
         'Review mismatch')
    need({r['creator'] for r in rows[:100]}.isdisjoint(r['creator'] for r in rows[100:]),
         'Creator stratum overlap')


def checkpoint(db, prior, build, locked, approve):
    db.execute('PRAGMA synchronous=FULL')
    db.execute('CREATE TABLE IF NOT EXISTS review (id INTEGER PRIMARY KEY, payload BLOB)')
    db.execute('''CREATE TABLE IF NOT EXISTS attempts (
        post TEXT, n INTEGER, prompt TEXT, started REAL, ms REAL, retry_at REAL,
        error TEXT, reply BLOB, PRIMARY KEY(post,n))''')
    # Only pending title reviews need a second payload. Drop it atomically
    # when saving the approved version in the original Stage 13.2 table.
    db.execute('''CREATE TABLE IF NOT EXISTS sample_cache (
        id INTEGER PRIMARY KEY, lock_sha256 TEXT, payload_sha256 TEXT, pending BLOB)''')
    locked = list(locked)
    lock_hash = checksum(encoded(locked))
    cache = db.execute('SELECT lock_sha256,payload_sha256,pending FROM sample_cache WHERE id=1').fetchone()
    record = db.execute('SELECT payload FROM review WHERE id=1').fetchone()
    if record:
        digest = checksum(record[0])
        need(cache is None or cache == (lock_hash, digest, None), 'Reviewed cache mismatch')
        need(all(e['review'] == digest for e in prior), 'Recovery sample changed')
        rows = json.loads(record[0])
        validate_sample(rows, locked, reviewed=True)
        if cache is None:
            # Older runs already persisted the reviewed rows before RUN ONCE.
            with db:
                db.execute('INSERT INTO sample_cache VALUES (1,?,?,NULL)', (lock_hash, digest))
        print('Verified 200 reviewed posts. Skipping archive scan and title review.')
        return rows, digest

    need(not prior and not db.execute('SELECT 1 FROM attempts LIMIT 1').fetchone(), 'Recovery checkpoint missing')
    if cache:
        lock, digest, pending = cache
        need(lock == lock_hash and pending is not None and checksum(pending) == digest, 'Pending cache mismatch')
        rows = json.loads(pending)
        validate_sample(rows, locked, reviewed=False)
        print('Verified 200 reconstructed posts. Skipping archive scan. Title review required.')
    else:
        rows = list(build())
        validate_sample(rows, locked, reviewed=False)
        pending = encoded(rows)
        with db:
            db.execute('INSERT INTO sample_cache VALUES (1,?,?,?)', (lock_hash, checksum(pending), pending))

    rows = approve(rows)
    validate_sample(rows, locked, reviewed=True)
    payload = encoded(rows)
    digest = checksum(payload)
    with db:
        db.execute('INSERT INTO review VALUES (1,?)', (payload,))
        db.execute('UPDATE sample_cache SET payload_sha256=?,pending=NULL WHERE id=1', (digest,))
    return rows, digest


def collect(db, rows, policy, send, expires, clock=time):
    """Commit the attempt before transport and the raw reply before parsing it.

    A pending attempt after process death is ambiguous. Never silently replay it.
    A UNIQUE(post,n) claim also prevents concurrent operators sending duplicates.
    """
    from src.llm.adapter import charge
    answers = []
    last = db.execute('SELECT max(started) FROM attempts').fetchone()[0]
    # On resume a fresh monotonic interval avoids wall-clock discontinuities.
    deadline = clock.monotonic() + (MIN_INTERVAL if last is not None else 0)
    for i, row in enumerate(rows, 1):
        post = row['post']
        text = prompt(row, policy)
        while True:
            previous = db.execute('SELECT n,prompt,ms,retry_at,reply FROM attempts WHERE post=? '
                                  'ORDER BY n DESC LIMIT 1', (post,)).fetchone()
            n = 0
            if previous:
                number, saved_prompt, ms, retry_at, raw = previous
                need(saved_prompt == text, 'Checkpoint prompt mismatch')
                if raw is not None:
                    reply = json.loads(raw)
                    need(reply.get('modelVersion') == MODEL and charge(reply.get('usageMetadata', {}))
                         is not None, 'Provider model or usage unavailable. Preserve checkpoint for review')
                    answers.append((reply, ms))
                    break
                n = number + 1
                need(retry_at is not None and n <= len(BACKOFF), 'Unresolved or exhausted request')
                deadline = max(deadline, clock.monotonic() + retry_at - clock.time())
            while (delay := deadline - clock.monotonic()) > 0:
                need(clock.time() + delay < expires, 'Recovery authorization expired')
                clock.sleep(delay)
            need(clock.time() < expires, 'Recovery authorization expired')
            with db:
                db.execute('INSERT INTO attempts(post,n,prompt,started) VALUES(?,?,?,?)',
                           (post, n, text, clock.time()))
            print(f'[{i}/200] attempt {n+1}', flush=True)
            start = clock.monotonic()
            deadline = start + MIN_INTERVAL
            try:
                need(clock.time() < expires, 'Recovery authorization expired')
                reply = send(text)
            except Exception as exc:
                retry = transient(exc) and n < len(BACKOFF)
                wait = BACKOFF[n] if retry else 0
                code = type(exc).__name__
                if isinstance(exc, HTTPError):
                    code = f'HTTP {exc.code}'
                    wait = max(wait, retry_after(exc.headers))
                    exc.close()
                with db:
                    db.execute('UPDATE attempts SET ms=?,error=?,retry_at=? WHERE post=? AND n=?',
                               ((clock.monotonic()-start)*1000, code, clock.time()+wait if retry else None, post, n))
                if not retry:
                    raise RuntimeError(f'{code}. Stopped with checkpoint retained') from None
                print(f'{code}. Retrying in {wait}s.', flush=True)
                deadline = max(deadline, clock.monotonic()+wait)
            else:
                with db:
                    db.execute('UPDATE attempts SET ms=?,reply=? WHERE post=? AND n=?',
                               ((clock.monotonic()-start)*1000, encoded(reply), post, n))
    return answers


def summarize(vault, db, rows, answers, policy, cases, abort):
    from src.llm.adapter import charge
    need(len(answers) == len(rows) == 200, 'Incomplete recovery')
    # Reuse the exact scoring/invalid-answer path, with a pure checkpoint reader
    # instead of a transport. The roster order follows frozen paired.sample().
    roster = {r['creator']: 'seen' if i < 100 else 'unseen' for i, r in enumerate(rows)}
    cache = iter(answers)
    records = paired.benchmark([(r, history(r)) for r in rows], roster, policy,
                               lambda r, h: cases[r['post']][0], lambda _: next(cache)[0],
                               charge, lambda *args: None)
    result = paired.comparison(records, {k: v[1] for k, v in cases.items()})
    meters = [r['usageMetadata'] for r, _ in answers]
    times = sorted(ms for _, ms in answers)
    errors = dict(db.execute('SELECT error,count(*) FROM attempts WHERE error IS NOT NULL GROUP BY error'))
    result.update(model=MODEL, prompt=policy['prompt'], responses=len(answers),
                  input_tokens=sum(m['promptTokenCount'] for m in meters),
                  output_tokens=sum(m['candidatesTokenCount'] for m in meters),
                  thoughts_tokens=sum(m.get('thoughtsTokenCount') or 0 for m in meters),
                  cost_usd=str(sum(Decimal(charge(m)) for m in meters)),
                  latency_ms=dict(mean=statistics.mean(times), median=statistics.median(times),
                                  p95=times[189], maximum=times[-1]),
                  failed_attempts=errors, original_timeout_ms=abort['latency_ms'],
                  billing='Recorded responses only. Unknown usage on transport failures.',
                  bootstrap='1000 paired creator resamples, seed 42. Delta = Gemini MAE minus Caption MAE.')
    result['total_tokens'] = result['input_tokens'] + result['output_tokens'] + result['thoughts_tokens']
    local = json.loads((vault/'local.json').read_bytes())
    commit = original_events(vault)[0]['data']['approval_commit']
    combined = dict(frozen_commit=commit, note=local['note'], intel=local['intel'],
                    trend=local['trend']['means'], auditor=local['auditor']['by_seed'],
                    spending=local['spending']['totals'], paired=result)
    lines = ['# Final evaluation · Gemini recovery', '', local['note'], '',
             f'Evaluated commit `{commit}` · `{MODEL}`', '', result['bootstrap'], '',
             '| Sample | Posts | Always-zero | Caption | Gemini | Delta | Paired 95% CI |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for group in ('all', 'seen', 'unseen'):
        m = result['mae'][group]
        diff = m['improvement']['gemini']
        lo, hi = diff['ci95']
        lines.append(f"| {group} | {m['n']} | {m['zero']:.5f} | {m['caption']:.5f} | "
                     f"{m['gemini']:.5f} | {diff['delta']:+.5f} | [{lo:.5f}, {hi:.5f}] |")
    lines += ['', f"200 replies, {result['invalid']} invalid. {result['total_tokens']} tokens "
              f"({result['input_tokens']} input, {result['output_tokens']} output, "
              f"{result['thoughts_tokens']} thoughts). USD {result['cost_usd']}.",
              f"Median {statistics.median(times):.0f} ms, p95 {times[189]:.0f} ms. "
              f"Prior timeout {abort['latency_ms']/1000:.3f}s. Recovery failures {sum(errors.values())}.",
              result['billing'], '', '## Saved local scores', '']
    for cohort, scores in combined['intel'].items():
        lines.append(f"- Caption MAE ({cohort}, {scores['rows']} posts) {scores['caption']['mae'][0]:.5f} "
                     f"vs always-zero {scores['zero']['mae'][0]:.5f}")
    for arm, scores in combined['trend'].items():
        lines.append(f"- Trend Scout ({arm}) {scores['score']:.2f}/10")
    if 'total' in combined['auditor']:
        total = combined['auditor']['total']
        lines.append(f"- Auditor {total['auditor']['mean']:.2f}/10 vs jump {total['jump']['mean']:.2f}/10")
    for budget, scores in combined['spending'].items():
        clean = scores['clean']
        lines.append(f"- INR {int(budget):,} · {clean['full']['score']:,.0f} views vs planner "
                     f"{clean['planner']['score']:,.0f} and most-followed {clean['followers']['score']:,.0f}")
    lines += ['', 'See combined.json for aggregate intervals, ablations and stress results.']
    return {'combined.json': json.dumps(combined, indent=2, allow_nan=False).encode(),
            'combined.md': ('\n'.join(lines)+'\n').encode()}


def main():
    from src.llm.adapter import config, generate_raw
    need(sys.stdin.isatty() and __debug__ and sys.version_info[:2] == (3, 11), 'Interactive Python 3.11 required')
    need(os.getenv('FINAL') != '1' and os.getenv('LIVE_LLM') == '1'
         and os.getenv('GEMINI_API_KEY', '').strip(), 'Unset FINAL, set LIVE_LLM=1 and provide the API key via environment')
    vault = gate.ROOT/'journal'
    need(not gate.ROOT.is_symlink() and not vault.is_symlink() and
         not any(p.is_symlink() for p in vault.iterdir()), 'Linked release path')
    approval, receipt = gate.evidence(gate.ROOT)
    # Derive both values from the SHA-256 pinned record, never from a current branch.
    inputs = original_events(vault)[0]['data']
    commit = inputs['approval_commit']
    tag = 'refs/tags/' + inputs['policy']['tag']
    need(gate.git('rev-parse', tag+'^{commit}') == commit and gate.git('cat-file', '-t', tag) == 'tag'
         and not gate.git('status', '--porcelain') and not gate.git('diff', '--name-only', commit, '--',
             'src', 'config', 'splits/v2/manifest.json', 'eval/release', ':(exclude)eval/release/recover_gemini.py'),
         'Dirty tree, tag or frozen dependency drift')
    claims = list(vault.glob('*.once'))
    need(len(claims) == 1, 'Missing or ambiguous journal claim')
    claim = json.loads(claims[0].read_bytes())
    need(claim == dict(commit=commit, status='claimed', receipt=receipt['receipt_id'])
         and config['model'] == approval['model'] == MODEL, 'Wrong claim or model')
    policy, cases, eligible, first, abort, prior = saved(vault)
    # The old approval authenticates the original request only. Never extend it.
    gate.authorize(approval, commit, gate.git('rev-parse', tag), receipt,
                   datetime.fromtimestamp(first['time'], timezone.utc))
    need(not any(e['event'] == 'complete' for e in prior), 'Already complete')
    print('Original request timed out. It and retries may still be billed. No final scoring will rerun.')
    print('Proceed only with separate permission for this recovery, disclosure, pricing and retries.')
    ref = input('Recovery approval reference (no secrets): ').strip()
    until = input('Recovery approval expiry UTC (YYYY-MM-DDTHH:MM:SSZ): ').strip()
    expires = datetime.strptime(until, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp()
    need(ref and expires > time.time() and input('Type RECOVER GEMINI to review: ') == 'RECOVER GEMINI', 'Cancelled')
    from eval.release.metrics import means  # Check bootstrap dependencies before any paid request.
    def build():
        path = Path(approval['archive'])
        posts = Path('data/processed/posts.parquet')
        manifest = json.loads(Path('splits/v2/manifest.json').read_bytes())
        hashes = {Path(k.replace(chr(92), '/')): v for k, v in manifest['sha256'].items()}
        verified(posts, hashes[posts])
        verified(path, approval['archive_sha256'])
        return recover_inputs(path, posts, policy, cases, eligible)

    options = {k: policy[k] for k in ('temperature', 'maxOutputTokens', 'topP')}
    options['responseSchema'] = SCHEMA
    with closing(sqlite3.connect(vault/'gemini-recovery.sqlite')) as db:
        rows, digest = checkpoint(db, prior, build, cases, lambda rows: review(rows, first, policy))
        remaining = 200 - db.execute('SELECT count(*) FROM attempts WHERE reply IS NOT NULL').fetchone()[0]
        print(f'{remaining} replies outstanding. Up to three paid retries per post. CTRL+C cancels.')
        confirm_run()
        need(time.time() < expires and saved(vault)[-1] == prior, 'Approval expired or evidence changed')
        audit(vault, event='resume' if prior else 'start', review=digest, commit=gate.git('rev-parse', 'HEAD'),
              approval_sha256=checksum(ref.encode()), expires=until, outstanding=remaining, model=MODEL,
              original_prefix=PREFIX, original_timeout_ms=abort['latency_ms'], timeout_seconds=60,
              first_redacted=prompt(rows[0], policy) != first['prompt'], backoff=BACKOFF, spacing=MIN_INTERVAL)
        try:
            answers = collect(db, rows, policy, lambda text: generate_raw(text, 60, options), expires)
            saved(vault)
            outputs = summarize(vault, db, rows, answers, policy, cases, abort)
            for name, content in outputs.items():
                path = vault/name
                if not path.exists():
                    with path.open('xb') as f:
                        f.write(content)
                        f.flush()
                        os.fsync(f.fileno())
                verified(path, checksum(content))
        except BaseException as exc:
            audit(vault, event='stopped', review=digest, reason=type(exc).__name__,
                  replies=db.execute('SELECT count(*) FROM attempts WHERE reply IS NOT NULL').fetchone()[0])
            raise
        audit(vault, event='complete', review=digest, replies=len(answers),
              attempts=db.execute('SELECT count(*) FROM attempts').fetchone()[0],
              outputs={name: checksum(content) for name, content in outputs.items()})
        print('Recovery complete. Private combined.json and combined.md in', vault)


if __name__ == '__main__':
    main()
