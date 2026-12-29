"""Stage 17C. Development-only quantiles and chronological calibration rehearsal."""
import json
from eval.channel_history import WORK, locked_rows, verify, folder, np, lgb, day, start, end, lag
from src.intel.windows import correction, widen


def masks(days):
    if days.max() > end:
        raise ValueError("Only training and tuning rows are allowed")
    train = days < start - lag
    tune = days >= start
    dates = days[tune]
    check = dates >= day("2019-07-01")
    calibrate = dates <= day("2019-06-23")
    if not check.any() or not calibrate.any() or dates[calibrate].max()+lag >= dates[check].min():
        raise ValueError("Insufficient gap for calibration")
    return train, tune, calibrate, check


def design(rows, history, text, mode):
    if mode == "plan":
        return np.column_stack([rows[:,5:21], history])
    if mode != "caption":
        raise ValueError(mode)
    return np.column_stack([rows[:,5:28], history, text])


def quantiles(x, y, train, tune, leaves):
    # Fixed before scoring. A larger minimum node size regularizes the deeper trees.
    opts = dict(objective="quantile", num_leaves=leaves, min_data_in_leaf=80 if leaves==28 else 120,
                learning_rate=.055, seed=42, deterministic=True, force_col_wise=True,
                num_threads=3, verbosity=-1)
    dataset = lgb.Dataset(x[train], label=y[train])
    validation = x[tune].astype("f4")
    predictions = []
    for alpha in (.1,.5,.9):
        model = lgb.train(dict(opts, alpha=alpha), dataset, num_boost_round=120)
        predictions.append(model.predict(validation, num_threads=3))
    return np.sort(np.column_stack(predictions),axis=1)


def paired_ci(gain, creators):
    _, index = np.unique(creators, return_inverse=True)
    n = np.bincount(index)
    sums = np.bincount(index, weights=gain)
    draws = np.random.default_rng(42).integers(len(n),size=(1000,len(n)))
    return np.quantile(sums[draws].sum(axis=1)/n[draws].sum(axis=1), [.025,.975]).tolist()


def metrics(q, y, calibration, check, creators, reference, small):
    if np.any(calibration & check) or not np.isfinite(q).all():
        raise ValueError("Invalid rehearsal")
    delta = correction(y[calibration], q[calibration])
    lo, mid, hi = widen(q[check], delta).T
    error = np.abs(y-q[:,1])
    below = float((y[check]<lo).mean())
    above = float((y[check]>hi).mean())
    return dict(mae=float(error.mean()), july_mae=float(np.abs(y[check]-mid).mean()),
                ci_vs_stage9=paired_ci(np.abs(y-reference[:,1])-error,creators),
                ci_vs_28=paired_ci(np.abs(y-small[:,1])-error,creators),
                coverage=1-below-above, below=below, above=above,
                width=float((hi-lo).mean()), correction=float(delta[0]))


def run():
    # Separate cache checks for derived development features outside the release manifest.
    verify(WORK/"text.npy","a653fd2a6232f5648b799219d7df1b8bf9149ca94b7e40782d263712b2c4e959")
    verify(folder/"history.npy","7296750715eecd2f9064e6c2d2ce79210b506258cc114a9e8286c2a9f609cd10")
    all_rows = locked_rows()
    keep = all_rows[:,1] <= end
    rows = all_rows[keep]
    train, tune, calibration, check = masks(rows[:,1])
    counts = [int(m.sum()) for m in (train,tune,calibration,check)]
    if counts != [535809,14684,7406,3553]:
        raise ValueError(f"Unexpected cohort: {counts}")
    history = np.load(folder/"history.npy",mmap_mode="r")[keep]
    output = dict(status="PROVISIONAL", counts=counts, prefix_pct=16.715)
    for mode in ("caption","plan"):
        x = design(rows,history,np.load(WORK/"text.npy") if mode=="caption" else None,mode)
        reference = np.load(folder/f"{mode}.npy")[keep[all_rows[:,1]>=start]]
        candidates = {"stage9":reference}
        for leaves in (28,56):
            if mode=="plan" and leaves==28:
                # Same 28-leaf feature set and fit as Stage 9A.
                candidates["28"] = reference
            else:
                candidates[str(leaves)] = quantiles(x,rows[:,3],train,tune,leaves)
            print(mode, leaves, "ready", flush=True)
        candidates["blend"] = (candidates["28"]+candidates["56"])/2
        output[mode] = {}
        for name, pred in candidates.items():
            result = metrics(pred, rows[tune,3], calibration, check, rows[tune,0],
                             reference,candidates["28"])
            output[mode][name] = result
            print(mode,name,result,flush=True)
    (WORK/"ensemble.json").write_text(json.dumps(output, indent=2))


if __name__ == "__main__":
    run()
