"""Entirely synthetic recovery. No network, real journal, archive or weights."""
import gzip
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import chdir, closing
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from eval.release import recover_gemini as r
from eval.release.metrics import means
from src.ingest.storage import pa, pq
from src.llm import adapter


class Clock:
    now = 1514937600.

    def time(self):
        return self.now

    monotonic = time

    def sleep(self, seconds):
        self.now += seconds


def reply():
    return dict(modelVersion=r.MODEL, usageMetadata=dict(promptTokenCount=10, candidatesTokenCount=4,
                                                        thoughtsTokenCount=1),
                candidates=[dict(finishReason='STOP', content=dict(parts=[dict(text='{"views": 100}')]))])


class Recovery(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(chdir(self.root))
        self.vault = self.root/'journal'
        self.vault.mkdir()
        self.commit = 'a'*40
        self.policy = dict(tag=r.gate.TAG, prompt='Frozen instruction', start='2018-02-01', end='2018-03-28',
                           lag=7, temperature=0, maxOutputTokens=512, topP=1)
        Path('config').mkdir()
        Path('config/release_policy.json').write_bytes(r.encoded(self.policy))
        self.policy['model'] = r.MODEL
        self.dbfile = self.vault/'gemini-recovery.sqlite'
        self.rows = [dict(post=r.checksum(f'id{i}'.encode()), creator=i//2, caption=f'Fixture {i}',
                          date='2018-02-10', history=list(range(1, 11))) for i in range(200)]
        self.rows[0]['caption'] = 'Check HandleHere'
        self.rows[0]['history'] = list(range(2, 11)) + [22]
        self.locked = [row['post'] for row in self.rows]
        intel = {row['post']: [[-1., .2, 1.], 100] for row in self.rows}
        intel[r.checksum(b'prior')] = [[-1., .2, 1.], 22]
        local = dict(note='Synthetic', intel=dict(seen=dict(rows=100, caption=dict(mae=[.1]), zero=dict(mae=[.2]))),
                     trend=dict(means=dict(lightgbm=dict(score=3))),
                     auditor=dict(by_seed=dict(total=dict(auditor=dict(mean=6), jump=dict(mean=2)))),
                     spending=dict(totals={'600000': dict(clean={k: dict(score=42)
                                                for k in ('full', 'planner', 'followers')})}))
        self.results = {'intel.json': r.encoded(intel), 'local.json': r.encoded(local)}
        for name, content in self.results.items():
            (self.vault/name).write_bytes(content)
        first = self.rows[0]['post']
        events = [('inputs', dict(policy=self.policy, approval_commit=self.commit)),
                  ('intel_predictions', r.checksum(self.results['intel.json'])),
                  ('local_results', r.checksum(self.results['local.json'])),
                  ('locked', dict(ids=[x['post'] for x in self.rows])),
                  ('request', dict(post=first, model=r.MODEL, time=self.clock.time(),
                                   prompt=r.prompt(self.rows[0], self.policy))),
                  ('abort', dict(kind='TimeoutError', post=first, latency_ms=60344.))]
        self.prefix = b''.join(r.encoded(dict(kind=k, data=v))+b'\r\n' for k, v in events)
        (self.vault/'private.jsonl').write_bytes(self.prefix)
        self.enterContext(patch.object(r, 'PREFIX', r.checksum(self.prefix)))

    def test_live_path_mocked_preserves_evidence_and_resumes(self):
        archive = self.root/'fixture.gz'
        with gzip.open(archive, 'wb') as f:
            def emit(ch, key, title, day='2018-02-10', views=100):
                f.write(r.encoded(dict(channel_id=ch, display_id=key, title=title, upload_date=day,
                                       view_count=views)) + b'\n')
            emit('c000', 'prior', 'Visible on boundary', '2018-02-03', 22)
            emit('c000', 'recent', 'Invisible', '2018-02-04', 999)
            emit('other', 'unrelated', 'Not selected')
            for i, row in enumerate(self.rows):
                emit(f'c{i//2:03}', f'id{i}', row['caption'])
        posts = Path('data/processed/posts.parquet')
        posts.parent.mkdir(parents=True)
        pq.write_table(pa.Table.from_pylist([dict(ch=f'c{i:03}', id=f'h{i}_{j}', d=f'2018-01-{j:02}', views=j)
                                            for i in range(100) for j in range(1, 11)]), posts)
        Path('splits/v2').mkdir(parents=True)
        Path('splits/v2/manifest.json').write_bytes(r.encoded(dict(sha256={str(posts): r.checksum(posts.read_bytes())})))
        receipt = dict(receipt_id='test', commit=self.commit, submitted=True, organizer='synthetic',
                       submitted_utc='2018-01-01T00:00:00Z', cutoff_utc='2018-01-02T00:00:00Z')
        cert = dict(commit=self.commit, tag_object='b'*40, model=r.MODEL, archive=str(archive),
                    archive_sha256=r.checksum(archive.read_bytes()), organizer_cutoff=receipt['cutoff_utc'],
                    authorized=True, operator_approved=True, sharing_approved=True, approved_utc='2018-01-02T02:00:00Z',
                    expires_utc='2018-01-04T00:00:00Z', policy_approved=True, provider_approved=True,
                    authorized_requests=200)
        r.gate.claim(self.vault, receipt)
        self.enterContext(patch.object(r.gate, 'ROOT', self.root))
        self.enterContext(patch.object(r.gate, 'evidence', return_value=(cert, receipt)))
        self.enterContext(patch.object(r.gate, 'git', side_effect=lambda cmd, *a:
                          'tag' if cmd == 'cat-file' else ('b'*40 if a == ('refs/tags/' + r.gate.TAG,)
                          else self.commit) if cmd == 'rev-parse' else ''))
        self.enterContext(patch.object(r.sys.stdin, 'isatty', return_value=True))
        self.enterContext(patch.dict(os.environ, FINAL='0', LIVE_LLM='1', GEMINI_API_KEY='synthetic'))
        self.enterContext(patch.object(r.time, 'time', self.clock.time))
        # Inject the simulated clock into the request loop as well as approval checks.
        self.enterContext(patch.object(r.time, 'monotonic', self.clock.monotonic))
        self.enterContext(patch.object(r.time, 'sleep', self.clock.sleep))
        attempts = []
        prompts = []
        def provider(text, timeout, options):
            self.assertEqual(timeout, 60)
            self.assertEqual(options, dict(temperature=0, maxOutputTokens=512, topP=1, responseSchema=r.SCHEMA))
            attempts.append(self.clock.time())
            if len(attempts) == 1:
                raise TimeoutError()
            if len(attempts) == 2:
                raise HTTPError('fixture', 429, 'limited', {}, None)
            if len(attempts) == 3:
                raise URLError(ConnectionResetError())
            prompts.append(text)
            return reply()
        self.enterContext(patch.object(adapter, 'generate_raw', side_effect=provider))
        consent = ['test', '2018-01-03T01:00:00Z', 'RECOVER GEMINI']
        with patch('builtins.input', side_effect=consent+['Check redacted']+['']*199+['', ' \t ', 'RUN ONCE']):
            with self.assertRaisesRegex(PermissionError, 'expired'):
                # Stop after a committed answer, before sending the next request.
                self.clock.now += 3527
                r.main()
        self.assertEqual(len(prompts), 1)
        self.assertEqual([b-a for a, b in zip(attempts, attempts[1:])], [10, 20, 40])
        with patch.object(r, 'recover_inputs', side_effect=AssertionError), patch(
                'builtins.input', side_effect=['test', '2018-01-03T03:00:00Z', 'RECOVER GEMINI', 'RUN ONCE']):
            r.main()
        self.assertEqual(len(attempts), 203)
        self.assertTrue(all(b-a >= 5 for a, b in zip(attempts, attempts[1:])))
        self.assertEqual(len(set(prompts)), 200)
        self.assertNotIn('HandleHere', prompts[0])
        self.assertEqual(json.loads(prompts[0].split('\n')[1])['history'], [22]+list(range(10, 1, -1)))
        summary = json.loads((self.vault/'combined.json').read_bytes())['paired']
        self.assertEqual([summary['mae'][k]['n'] for k in ('all','seen','unseen')], [200,100,100])
        self.assertEqual(summary['mae']['all']['gemini'], 0)
        self.assertEqual(summary['total_tokens'], 3000)
        self.assertAlmostEqual(float(summary['cost_usd']), .002)
        self.assertIn('Paired 95% CI', (self.vault/'combined.md').read_text(encoding='utf8'))
        self.assertTrue((self.vault/'private.jsonl').read_bytes().startswith(self.prefix))
        for name, original in self.results.items():
            self.assertEqual((self.vault/name).read_bytes(), original)
        with self.assertRaisesRegex(PermissionError, 'Already complete'):
            r.main()

    def test_changed_saved_results_fail_before_recovery(self):
        for name, original in self.results.items():
            path = self.vault/name
            path.write_bytes(original+b' ')
            with self.assertRaises(PermissionError):
                r.saved(self.vault)
            path.write_bytes(original)

    def test_retry_ceiling_survives_restart(self):
        with closing(sqlite3.connect(self.dbfile)) as db:
            r.checkpoint(db, [], lambda: self.rows, self.locked, lambda rows: rows)
            with patch.object(adapter, 'generate_raw', side_effect=TimeoutError) as send:
                for _ in range(2):
                    with self.assertRaises((RuntimeError, PermissionError)):
                        r.collect(db, self.rows, self.policy, send, self.clock.time()+500, self.clock)
                self.assertEqual(send.call_count, 4)

    def test_authentication_error_never_retried(self):
        self.assertFalse(r.transient(HTTPError('fixture', 403, '', {}, None)))
        self.assertFalse(r.transient(ValueError('invalid provider data')))

    def test_unknown_inflight_request_blocks_replay(self):
        with closing(sqlite3.connect(self.dbfile)) as db:
            r.checkpoint(db, [], lambda: self.rows, self.locked, lambda rows: rows)
            with patch.object(adapter, 'generate_raw', side_effect=KeyboardInterrupt) as send:
                with self.assertRaises(KeyboardInterrupt):
                    r.collect(db, self.rows, self.policy, send, self.clock.time()+500, self.clock)
                with self.assertRaisesRegex(PermissionError, 'Unresolved'):
                    r.collect(db, self.rows, self.policy, send, self.clock.time()+500, self.clock)
                self.assertEqual(send.call_count, 1)

    def test_first_caption_cannot_be_approved_by_buffered_enter(self):
        with patch('builtins.input', return_value=''):
            with self.assertRaisesRegex(PermissionError, 'Explicit review'):
                r.review(self.rows, dict(prompt=r.prompt(self.rows[0], self.policy)), self.policy)

    def test_confirmation_only_skips_blank_lines(self):
        with patch('builtins.input', side_effect=['', '   ', '\t', 'RUN ONCE']) as ask:
            r.confirm_run()
            self.assertEqual(ask.call_count, 4)
        for wrong in ['no', 'run once', ' RUN ONCE', 'RUN ONCE ']:
            with patch('builtins.input', side_effect=['', wrong, 'RUN ONCE']) as ask:
                with self.assertRaisesRegex(PermissionError, 'Cancelled'):
                    r.confirm_run()
                self.assertEqual(ask.call_count, 2)
        with patch('builtins.input', side_effect=[' ', KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                r.confirm_run()

    def test_interrupted_review_then_cancelled_confirmation_never_rescans(self):
        build = Mock(return_value=iter(self.rows))
        approve = Mock(side_effect=[KeyboardInterrupt, self.rows])
        with closing(sqlite3.connect(self.dbfile)) as db:
            with self.assertRaises(KeyboardInterrupt):
                r.checkpoint(db, [], build, self.locked, approve)
            self.assertEqual(db.execute('SELECT count(*) FROM review').fetchone()[0], 0)
        with closing(sqlite3.connect(self.dbfile)) as db:
            rows, digest = r.checkpoint(db, [], build, self.locked, approve)
            self.assertIsNone(db.execute('SELECT pending FROM sample_cache').fetchone()[0])
            with patch('builtins.input', return_value='cancel'), self.assertRaises(PermissionError):
                r.confirm_run()
        with closing(sqlite3.connect(self.dbfile)) as db:
            self.assertEqual(r.checkpoint(db, [], build, self.locked, approve), (rows, digest))
            self.assertEqual(db.execute('SELECT count(*) FROM attempts').fetchone()[0], 0)
        build.assert_called_once()
        self.assertEqual(approve.call_count, 2)

    def test_legacy_review_cache_checked_before_migration(self):
        forbidden = Mock(side_effect=AssertionError)
        with closing(sqlite3.connect(self.dbfile)) as db:
            db.execute('CREATE TABLE review (id INTEGER PRIMARY KEY, payload BLOB)')
            payload = r.encoded(self.rows)
            with db:
                db.execute('INSERT INTO review VALUES (1,?)', (payload,))
            with self.assertRaisesRegex(PermissionError, 'ordered release lock'):
                r.checkpoint(db, [], forbidden, self.locked[::-1], forbidden)
            self.assertEqual(r.checkpoint(db, [], forbidden, self.locked, forbidden),
                             (self.rows, r.checksum(payload)))
            with db:
                db.execute('UPDATE review SET payload=?', (payload+b' ',))
            with self.assertRaisesRegex(PermissionError, 'Reviewed cache mismatch'):
                r.checkpoint(db, [], forbidden, self.locked, forbidden)

    def test_pending_cache_tamper_never_reaches_review(self):
        forbidden = Mock(side_effect=AssertionError)
        with closing(sqlite3.connect(self.dbfile)) as db:
            with self.assertRaises(KeyboardInterrupt):
                r.checkpoint(db, [], lambda: self.rows, self.locked, Mock(side_effect=KeyboardInterrupt))
            with self.assertRaisesRegex(PermissionError, 'Pending cache mismatch'):
                r.checkpoint(db, [], forbidden, self.locked[::-1], forbidden)
            with db:
                db.execute('UPDATE sample_cache SET pending=?', (b'[]',))
            with self.assertRaisesRegex(PermissionError, 'Pending cache mismatch'):
                r.checkpoint(db, [], forbidden, self.locked, forbidden)
