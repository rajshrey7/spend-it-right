"""Development-only decoupling features and calibrated four-class comparison."""
from datetime import timedelta

from eval.auditor_v2 import (partition, load_histories, fit, train_models, calibrator,
                             evaluate, summarize, extract, expit, logit, np)
from eval.baselines.baselines import dates
from src.intel import lag


def visible(publication, observed, as_of):
    # Snapshot must be known by day seven. Planner decisions precede the
    # day's uploads. Missing provenance cannot be replaced with a guessed lag.
    maturity = publication + timedelta(days=lag)
    return lag == 7 and publication <= observed <= maturity < as_of <= dates[-1]


def decoupling(days, views, counts):
    """Inputs are sorted, mature posts with observed counts, including zeros."""
    if len(days) < 2:
        return np.zeros(5)
    # At each history edge use only the available part of the 31-post window.
    def windows31(values):
        padded = np.pad(values, 15, constant_values=np.nan)
        return np.lib.stride_tricks.sliding_window_view(padded, 31)

    y, likes = np.log1p(views), np.log1p(counts)
    residual = (y - np.nanmedian(windows31(y), axis=1)) - (likes - np.nanmedian(windows31(likes), axis=1))
    windows = windows31(residual)
    centers = np.nanmedian(windows, axis=1, keepdims=True)
    variance = (1.4826 * np.nanmedian(abs(windows - centers), axis=1))**2
    variance += 1.0 / (counts + 1.0)
    # Scan distinct half-open fortnights. Each membership change occurs
    # when a post enters at day-13 or leaves at day+1.
    starts = np.unique(np.r_[days - 13, days + 1])
    left = days.searchsorted(starts)
    right = days.searchsorted(starts + 14)
    keep = right - left >= 2
    if not keep.any():
        return np.zeros(5)
    left, right, starts = left[keep], right[keep], starts[keep]

    def sums(x, a, b):
        prefix = np.r_[0., x.cumsum()]
        return prefix[b] - prefix[a]

    # Gaussian shifted-mean LLR, four predeclared alternatives.
    precision = 1. / variance
    evidence = sums(residual * precision, left, right)
    mass = sums(precision, left, right)
    peaks = [(shift * evidence - .5 * shift**2 * mass).max(initial=0.)
             for shift in np.log([2., 3., 5., 8.])]
    ratio = y - np.log(counts + 10.)
    before, after = days.searchsorted(starts - 28), days.searchsorted(starts + 42)
    outside = left - before + after - right
    n = right - left
    flanks = sums(ratio, before, left) + sums(ratio, right, after)
    contrast = sums(ratio, left, right) / n - flanks / np.maximum(outside, 1)
    noise = sums(variance, left, right) / n**2
    noise += (sums(variance, before, left) + sums(variance, right, after)) / np.maximum(outside, 1)**2
    z = contrast / np.sqrt(np.maximum(noise, 1e-12))
    return np.r_[peaks, z[outside >= 2].max(initial=0.)]


def engagement_features(observations, *, dislikes=False):
    """Look up engagement separately so synthetic edits cannot scale counts."""
    def features(rows, lo, hi):
        base = extract(rows, lo, hi)
        points = []
        for published, key, views, *_ in rows:
            observation = observations.get(key)
            if observation is None:
                continue
            original_date, observed, likes, negative = observation
            if original_date != published or not visible(published, observed, hi):
                continue
            points.append((published.toordinal(), views, likes, negative))

        def channel(index):
            eligible = [p for p in points if type(p[index]) is int and p[index] >= 0]
            if len(eligible) < 2:
                return np.zeros(5)
            return decoupling(np.array([p[0] for p in eligible]),
                              np.array([p[1] for p in eligible], dtype=float),
                              np.array([p[index] for p in eligible], dtype=float))

        return np.r_[base, channel(2), channel(3)] if dislikes else np.r_[base, channel(2)]
    return features


def benchmark(observations=None, *, dislikes=False):
    histories, lo, hi = load_histories()
    train, calibration, valid = partition(histories)
    if tuple(map(len, (train, calibration, valid))) != (720, 180, 450):
        raise ValueError("Unexpected creator partition")
    if len(train.keys() | calibration.keys() | valid.keys()) != 1350:
        raise ValueError("Overlapping creators")
    features = extract
    if observations is not None:
        features = engagement_features(observations, dislikes=dislikes)
        def usable(row):
            item = observations.get(row[1])
            return (item is not None and item[0] == row[0] and visible(item[0], item[1], hi)
                    and type(item[2]) is int and item[2] >= 0)
        if not any(sum(map(usable, rows)) >= 2 for rows in train.values()):
            raise ValueError("No observable engagement pairs in training histories")
    x, y = fit(train, lo, hi, extract=features, samples=True)
    model = train_models(x, y, [('audit', None)])['audit']
    cx, cy = fit(calibration, lo, hi, extract=features, samples=True)

    def odds(z):
        p = 1 - model.predict(z, num_threads=1)[:, 0]
        return logit(np.clip(p, 1e-10, 1-1e-10))

    a, b = calibrator(expit(odds(cx)), cy)
    scores = evaluate(valid, lo, hi, features, lambda z: expit(a*odds(z)+b))
    return summarize(scores)


if __name__ == '__main__':
    print('Development control', benchmark(), flush=True)
