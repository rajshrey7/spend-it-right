"""Synthetic-only checks for engagement timing and view-only perturbations."""
from datetime import date, timedelta
from random import Random

from eval.ablate import plant
from eval.baselines.baselines import audit
from eval.engagement20 import decoupling, engagement_features, extract, np, visible
from eval.supervised_audit import augment


START = date(2019, 1, 1)
AS_OF = date(2019, 4, 1)


def history(owner):
    return [(START + timedelta(days=i), (owner, i), 1000, 'sample title', None, owner % 2)
            for i in range(70)]


def test_strict_engagement_visibility():
    week = timedelta(days=7)
    assert visible(START, START+week, START+week+timedelta(days=1))
    assert not visible(START, START+week, START+week)
    assert not visible(START, START+timedelta(days=8), AS_OF)
    assert not visible(START, START-timedelta(days=1), AS_OF)
    assert not visible(START, START+week, date(2019, 7, 9))


def test_spike_only_changes_views_in_training_benchmark_and_stress():
    histories = {i: history(i) for i in range(50)}
    engagement = {row[1]: (20+i, 3) for i, rows in histories.items() for row in rows}
    seen = []

    def check(original, edited):
        assert len(original) == len(edited)
        for before, after in zip(original, edited):
            assert before[:2] == after[:2] and before[3:] == after[3:]
            assert after[2] in (before[2], 5*before[2])
            assert engagement[before[1]] == engagement[after[1]]
        changed = [a[0] for a,b in zip(original, edited) if a[2] != b[2]]
        assert len(changed) == 14 and changed[-1]-changed[0] == timedelta(days=13)
        seen.append(True)

    check(histories[0], augment(histories[0], 'spike', histories[1], Random(42)))
    audit(histories, draws_count=1, evaluate=lambda edits, truth: {},
          observe_spike=lambda seed, owner, start, a, b: check(a, b))
    numeric = {k: [(r[0].toordinal(), *r[1:]) for r in rows] for k, rows in histories.items()}
    for owner, (kind, edited) in plant(numeric, numeric, 42).items():
        if kind == 'spike':
            check(histories[owner], [(date.fromordinal(r[0]), *r[1:]) for r in edited])
    assert len(seen) == 7


def test_late_counts_cannot_change_features_or_existing_detector_columns():
    rows = history(0)
    counts = {r[1]: (r[0], r[0]+timedelta(days=8), 50, 8) for r in rows}
    features = engagement_features(counts, dislikes=True)
    before = features(rows, START, AS_OF)
    np.testing.assert_array_equal(before[:-10], extract(rows, START, AS_OF))
    assert not before[-10:].any()
    for day, key, *_ in rows[25:39]:
        counts[key] = (day, AS_OF, 100000, 100000)
    np.testing.assert_array_equal(before, features(rows, START, AS_OF))


def test_multiscale_burst_evidence_and_poisson_floor():
    d = np.arange(70)
    views = np.full(70, 1000.)
    views[23:37] *= 5
    likes = np.full(70, 100.)
    signal = decoupling(d, views, likes)
    assert signal.argmax() == 2 and (signal > 0).all()
    assert np.all(signal > decoupling(d, views, views/10))
    assert np.all(signal > decoupling(d, views, np.zeros(70)))
    assert np.isfinite(decoupling(d, views, np.zeros(70))).all()
    assert not decoupling(d*20, views, likes).any()
