"""Development-only channel momentum and recurring-series experiments."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
import gzip
import hashlib
import json

from src.intel import day, start, end, lag, np, tmp
from src.intel.boost import folder, load_text, encode
from src.intel.fit import matrix, lgb
from src.planner.integrity import verify
from src.planner.snapshot import development, stream


ARCHIVE = Path("work/df_timeseries_en.tsv.gz")
MD5 = "689cf552e2a2c906ab7e41c01b2a8627"
WORK = Path("work/research17")
BUFFER = 14


def locked_rows():
    lock = json.loads(Path("config/development.lock.json").read_text())["private"]
    for path in [tmp/"rows.npy", tmp/"n.txt", folder/"vocabulary.json",
                 folder/"text.npz", folder/"caption.npy", folder/"plan.npy",
                 folder/"caption_0.5.txt", folder/"plan_0.5.txt"]:
        verify(path, lock[path.as_posix()])
    rows = matrix()[::2]
    if (not np.all(rows[:, 2] == 10) or rows[:, 1].max() > day("2019-07-28")
            or not np.array_equal(np.unique(rows[:,0]), np.arange(1350))
            or np.any(np.diff(rows[:,0]) < 0)):
        raise ValueError("Unexpected source rows")
    return rows


def weekly_records(lines, ids):
    """Reject non-roster rows before parsing any metrics."""
    roster = {ch.encode(): ch for ch in ids}
    records = defaultdict(list)
    if next(lines).strip().split(b"\t")[:7] != [
        b"channel", b"category", b"datetime", b"views", b"delta_views", b"subs", b"delta_subs"
    ]:
        raise ValueError("Unexpected weekly header")
    for line in lines:
        key = line.partition(b"\t")[0]
        if key not in roster:
            continue
        fields = line.split(b"\t")
        date = fields[2][:10].decode()
        if date > "2019-06-23":  # Last tuning post is July 7. Require a 14-day buffer.
            continue
        t = day(date)
        values = [float(fields[i] or b"nan") for i in (3, 5)]
        if all(np.isfinite(v) and v >= 0 for v in values):
            records[roster[key]].append((t, *values))
    return records


def weekly_features(records, dates, usual, buffer=BUFFER):
    # Use cumulative totals only for backward differences. Never fill from the future.
    out = np.full((len(dates), 6), np.nan)
    if not records:
        return out
    t, views, subs = np.asarray(sorted(records)).T
    if np.any(np.diff(t) <= 0) or buffer < BUFFER:
        raise ValueError("Ambiguous channel chronology")
    targets = dates[:, None] - buffer - np.array([0, 28, 56])
    idx = np.searchsorted(t, targets, side="right") - 1
    good = ((idx >= 0) & (targets-t[idx] < 7)).all(axis=1)
    if not good.any():
        return out
    v, s = views[idx[good]], subs[idx[good]]
    # A negative view delta may reflect a deletion. Do not turn it into positive growth.
    v_gain = v[:, :-1] - v[:, 1:]
    log_gain = np.log1p(np.where(v_gain >= 0, v_gain, np.nan))
    sub_growth = -np.diff(np.log1p(s), axis=1)
    out[good] = np.column_stack([
        log_gain[:, 0] - np.log1p(usual[good]), log_gain[:, 0] - log_gain[:, 1],
        sub_growth[:, 0], sub_growth[:, 0] - sub_growth[:, 1],
        log_gain[:, 0] - np.log1p(s[:, 0]), np.log1p(usual[good]) - np.log1p(s[:, 0])
    ])
    return out


def prepare_weekly(rows):
    ids, _ = development()
    with ARCHIVE.open("rb") as f:
        if hashlib.file_digest(f, "md5").hexdigest() != MD5:
            raise ValueError("Incomplete or changed Zenodo file")
    with gzip.open(ARCHIVE, "rb") as stream_in:
        records = weekly_records(stream_in, ids)
    rows = rows[rows[:,1] <= end]
    chunks = []
    edges = rows[:,0].searchsorted(np.arange(len(ids)+1))
    for i, ch in enumerate(ids):
        block = rows[edges[i]:edges[i+1]]
        chunks.append(weekly_features(records[ch], block[:,1], block[:,4]))
    x = np.vstack(chunks)
    WORK.mkdir(exist_ok=True)
    np.save(WORK/"weekly.npy", x)
    for split, keep in [("train", rows[:,1] < start-lag), ("tuning", rows[:,1] >= start)]:
        ok = keep & np.isfinite(x[:,2])
        print(split, "weekly coverage", ok.sum(), "/", keep.sum(),
              "creators", len(np.unique(rows[ok,0])), "/", len(np.unique(rows[keep,0])))


def recurring(x, views, bounds, which, usual):
    # Similarity to separate past episodes retains evidence that a pooled title loses.
    if np.any(bounds[which] > which) or np.any(bounds[which] < 10):
        raise ValueError("Invalid mature-history boundary")
    j = bounds[which, None] - np.arange(1, 51)
    ok = j >= 0
    j = np.maximum(j, 0)
    pairs = x[np.repeat(which, 50)].multiply(x[j.ravel()])
    sim = np.asarray(pairs.sum(axis=1)).reshape(j.shape)
    sim = np.where(ok, sim, 0)
    weights = sim**2 / np.sqrt(np.arange(1, 51))
    log_ratio = np.log1p(views[j]) - np.log1p(usual[:, None])
    mass = weights.sum(axis=1)
    return np.column_stack([sim.max(1), mass, (weights*log_ratio).sum(1)/(mass+.1),
                            (weights*np.abs(log_ratio)).sum(1)/(mass+.1)])


def prepare_text(rows, fitted=None):
    ids, _ = development()
    model, basis = load_text() if fitted is None else fitted
    offset = 0
    rows = rows[rows[:, 1] <= end]
    n = len(rows)
    extra = np.empty((n, 29), dtype="f4")
    groups = groupby(stream(ids, ["ch","d","id","views","title","tags"]), lambda r:r[0])
    for ix, (ch, group) in enumerate(groups):
        posts = sorted((day(d), uid, v, title, title+" "+(tags or ""))
                       for _, d, uid, v, title, tags in group if d <= "2019-07-07")
        days = np.array([p[0] for p in posts])
        bounds = days.searchsorted(days-lag, side="right")
        which = np.flatnonzero(bounds >= 10)
        if not len(which):
            continue
        block = slice(offset, offset+len(which))
        part = rows[block]
        values = np.array([p[2] for p in posts])
        if not np.all(part[:,0] == ix) or ids[ch] != f"C{ix+1:04d}":
            raise ValueError("Creator order changed")
        np.testing.assert_array_equal(part[:,1], days[which])
        np.testing.assert_allclose(part[:,3], np.log((values[which]+1)/(part[:,4]+1)), atol=1e-12)
        titles = model.transform([p[3] for p in posts])
        docs = [posts[i][4] for i in which]
        prior = [" ".join(p[3] for p in posts[b-10:b]) for b in bounds[which]]
        extra[block,:25] = encode(model,basis,docs,prior)
        extra[block,25:] = recurring(titles,values,bounds,which,part[:,4])
        offset += len(which)
    if offset != n:
        raise ValueError("Missing text history")
    if fitted is not None:
        return extra
    WORK.mkdir(exist_ok=True)
    np.save(WORK/"text.npy", extra)


def compare(y, pred, ref, ids, dates):
    error = np.abs(pred-y)
    gain = np.abs(ref-y) - error
    _, group = np.unique(ids, return_inverse=True)
    count = np.bincount(group)
    sums = np.bincount(group, weights=gain)
    draws = np.random.default_rng(42).integers(len(count),size=(1000,len(count)))
    ci = np.quantile(sums[draws].sum(1)/count[draws].sum(1), [.025,.975])
    late = dates >= day("2019-07-01")
    print("MAE", error.mean(), "baseline", np.abs(ref-y).mean(), "gain CI", ci,
          "July 1-7", error[late].mean(), "baseline", np.abs(ref[late]-y[late]).mean(), flush=True)
    for week in range(4):
        ok = (dates-start)//7 == week
        print("Week",week+1,ok.sum(),"baseline and model",
              np.abs(ref[ok]-y[ok]).mean(),error[ok].mean(),flush=True)


def experiment(rows, mode, weekly, recurring_titles):
    keep = rows[:,1] <= end
    reference = np.load(folder/f"{mode}.npy")[keep[rows[:,1] >= start],1]
    rows = rows[keep]
    parts = [rows[:,5:21 if mode == "plan" else 28],
             np.load(folder/"history.npy", mmap_mode="r")[keep]]
    if mode == "caption":
        parts.append(np.load(WORK/"text.npy")[:, :29 if recurring_titles else 25])
    if weekly:
        parts.append(np.load(WORK/"weekly.npy"))
    x = np.column_stack(parts)
    train, tune = rows[:,1] < start-lag, rows[:,1] >= start
    if (train.sum(),tune.sum()) != (535809,14684):
        raise ValueError("Unexpected split")
    # Compare the reconstructed columns against the original median head.
    # The published comparator separately uses the sorted middle quantile.
    original = lgb.Booster(model_file=str(folder/f"{mode}_0.5.txt"))
    control = original.predict(x[tune, :original.num_feature()].astype("f4"), num_threads=3)
    print("Stage 9A median-only MAE", np.abs(control-rows[tune,3]).mean(), flush=True)
    # Same fixed Stage 9 median configuration. No tuning feedback to fitting.
    params = dict(objective="quantile", alpha=.5, num_leaves=28, min_data_in_leaf=80,
                  learning_rate=.055, num_threads=3, verbosity=-1, seed=42,
                  deterministic=True, force_col_wise=True)
    model = lgb.train(params, lgb.Dataset(x[train], label=rows[train,3]), 120)
    pred = model.predict(x[tune].astype("f4"), num_threads=3)
    print(mode,"weekly",weekly,"recurring",recurring_titles,flush=True)
    compare(rows[tune,3], pred, reference, rows[tune,0], rows[tune,1])
    if weekly:
        covered = np.isfinite(x[tune,-4])
        for status in (True, False):
            mask = covered == status
            if mask.any():
                y = rows[tune,3][mask]
                print("Weekly history available", status, len(y),
                      "MAE", np.abs(pred[mask]-y).mean(),
                      "baseline", np.abs(reference[mask]-y).mean(), flush=True)
    return pred


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["text","weekly","series","compare"])
    args = parser.parse_args()
    rows = locked_rows()
    if args.step == "text":
        prepare_text(rows)
    elif args.step == "weekly":
        prepare_weekly(rows)
    elif args.step == "series":
        experiment(rows, "caption", False, True)
    else:
        for mode in ("plan", "caption"):
            experiment(rows, mode, True, False)
        series = experiment(rows, "caption", False, True)
        both = experiment(rows, "caption", True, True)
        tune = rows[(rows[:,1] >= start) & (rows[:,1] <= end)]
        print("Adding weekly features to the recurring-title model")
        compare(tune[:,3], both, series, tune[:,0], tune[:,1])
