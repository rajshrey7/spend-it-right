"""Post-freeze research only. No model export, live integration or final scoring."""
from collections import defaultdict

from src.intel import cfg, day, np
from src.intel.features import publication_counts
from src.planner.snapshot import development, stream
import lightgbm as lgb


SLOTS = np.arange(1, 4)
FINAL = day("2019-08-05")
DATES = tuple(map(day, cfg["tuning"]))


def inputs(days, origin):
    # Upload activity is public before the plan. No view, title or follower inputs.
    prior = days[:days.searchsorted(origin)]
    if prior.searchsorted(origin - 7) < 10 or len(prior) - prior.searchsorted(origin - 28) < 3:
        return None
    edges = origin + np.arange(-112, 1, 7)
    weeks = np.diff(prior.searchsorted(edges))
    gaps = np.diff(prior[-10:])
    features = [*weeks, origin - prior[-1], np.median(gaps), gaps.max(),
                np.count_nonzero(weeks), weeks[-4:].sum(), weeks.std()]
    # Preserve the exact historical bin edges of the existing planner comparison.
    counts = np.asarray(publication_counts(prior, origin))
    return features, (counts[:, None] >= SLOTS).mean(axis=0)


def outcomes(days, origin):
    if origin + 28 > FINAL:
        raise ValueError("Window overlaps the sealed final period")
    count = days.searchsorted(origin + 28) - days.searchsorted(origin)
    return count >= SLOTS


def rows(histories, dates):
    for origin in dates:
        for index, days in enumerate(histories):
            pair = inputs(days, origin)
            if pair is not None:
                yield index, origin, *pair, outcomes(days, origin)


def run():
    if day(cfg["cutoff"]) != FINAL or DATES[-1] + 28 > FINAL:
        raise ValueError("Unexpected development boundary")
    ids, _ = development()
    by_creator = defaultdict(list)
    for ch, date in stream(ids, ["ch", "d"]):
        if ch not in ids or day(date) >= FINAL:
            raise ValueError("Outside development projection")
        by_creator[ch].append(day(date))
    histories = [np.sort(by_creator[ch]) for ch in sorted(ids)]
    # Non-overlapping training windows, last label June 2. No tuning early stopping.
    train = range(DATES[0] - 35, day(cfg["start"]) + 111, -28)
    _, _, x, _, y = map(np.asarray, zip(*rows(histories, train)))
    creator, dates, test, old, actual = map(np.asarray, zip(*rows(histories, DATES)))
    opts = dict(objective="binary", num_leaves=9, min_data_in_leaf=200,
                learning_rate=.05, num_threads=2, seed=42, deterministic=True,
                force_col_wise=True, verbosity=-1)
    estimates = []
    for target in y.T:
        model = lgb.train(opts, lgb.Dataset(x, label=target.astype(int)), 60)
        estimates.append(model.predict(test, num_threads=2))
    # Delivering a third post implies delivering the first two.
    new = np.minimum.accumulate(np.column_stack(estimates), axis=1)
    a, b = (np.square(p - actual) for p in (old, new))
    print("PROVISIONAL | 16.715% prefix | upload activity only, no brief filter")
    print("Training rows", len(y), "tuning rows", len(test), "creators", len(set(creator)))
    print("Brier scores by slot, lower is better", a.mean(0), b.mean(0))
    for label, d in zip(cfg["tuning"], DATES):
        print(label, int(sum(dates == d)), a[dates == d].mean(), b[dates == d].mean())
    # Resample complete creator histories to keep repeated dates together.
    _, ix = np.unique(creator, return_inverse=True)
    n = np.bincount(ix)
    change = np.bincount(ix, weights=(a - b).mean(1))
    draws = np.random.default_rng(42).integers(len(n), size=(1000, len(n)))
    ci = np.quantile(change[draws].sum(1) / n[draws].sum(1), [.025, .975])
    print("Overall", a.mean(), b.mean(), "baseline minus candidate 95% CI", ci)


if __name__ == "__main__":
    run()
