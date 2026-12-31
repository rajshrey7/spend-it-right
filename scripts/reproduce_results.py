"""Offline scorecard arithmetic for the published aggregate release. Python 3.11+."""
import hashlib
import json
import math
import sys
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "reports/final_repro/aggregates.json"
SHA256 = "5dd25b4a1eeddc74765c8f15fe91f788f5e1ffbf70f5f3f25b4a0377a372c00f"
GROUPS = ("seen", "unseen")
MODES = ("full", "planner", "followers", "minus_intel", "minus_trend",
         "minus_auditor", "stress_full", "stress_minus_auditor")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load():
    # A Git checkout may translate the generated JSON's LF line endings to CRLF.
    content = INPUT.read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(content).hexdigest() == SHA256, "SHA-256 mismatch for aggregates.json")
    return json.loads(content)


def interval(bounds, places=5):
    lo, hi = bounds
    require(lo <= hi, "Invalid confidence interval")
    return f"[{lo:+.{places}f}, {hi:+.{places}f}]"


def table(index, title, headers, rows):
    print(f"\n{index}. {title}")
    values = [headers, *rows]
    require(all(len(row) == len(headers) for row in values), "Column mismatch")
    widths = [max(len(str(v)) for v in column) for column in zip(*values)]
    for i, row in enumerate(values):
        print(" | ".join(str(v).ljust(w) if j == 0 else str(v).rjust(w)
                         for j, (v,w) in enumerate(zip(row,widths))).rstrip())
        if i == 0:
            print("-+-".join("-"*w for w in widths))


def intel(groups):
    rows = []
    for name in GROUPS:
        cohort = groups[name]
        base = cohort["zero"]["mae"][0]
        model, low, high = cohort["caption"]["mae"]
        saved = base - model
        rows.append([name, f"{cohort['rows']:,}", f"{cohort['creators']:,}",
                     f"{model:.5f}", f"[{low:.5f}, {high:.5f}]", f"{base:.5f}",
                     f"{saved:+.5f}", interval(cohort["gain_ci"]), f"{saved/base:.2%}"])
    table(1, "Intel / full history: log-ratio MAE",
          ["Group", "Posts", "Creators", "Intel", "95% CI", "Always-0", "Gain",
           "Paired 95% CI", "Reduction"], rows)
    short = groups["unseen"]["three"]["mae"][0]
    print(f"Three-post unseen diagnostic: {short:.5f} ({short:.4f}) vs {groups['unseen']['zero']['mae'][0]:.5f} Always-0")


def paired(sample):
    rows = []
    for name in (*GROUPS,"all"):
        g = sample[name]
        err = g["errors"]
        estimate = err["caption"]
        rows.append([name, g["n"], g["creators"], f"{estimate:.5f}", f"{err['zero']:.5f}",
                     f"{err['gemini']:.5f}", f"{err['gemini']-estimate:+.5f}",
                     interval(g["gain_ci"]["gemini"]), interval(g["gain_ci"]["zero"])])
    table(2,"Intel vs Gemini / identical captions",
          ["Group","Posts","Creators","Intel","Always-0","Gemini","Gain vs Gemini",
           "95% CI vs Gemini","95% CI vs zero"], rows)
    require(sample["all"]["n"] == sum(sample[k]["n"] for k in GROUPS) == 200,
            "Paired post count mismatch")
    for method, value in sample["all"]["errors"].items():
        mean = sum(sample[k]["n"]*sample[k]["errors"][method] for k in GROUPS)/200
        require(math.isclose(mean,value,abs_tol=1e-12), "Paired average mismatch")
    e = sample["all"]["errors"]
    print(f"MAE reduction vs Gemini {1-e['caption']/e['gemini']:.2%}, "
          f"paired coverage {sample['coverage']:.1%}, invalid {sample['invalid']}, "
          f"missing {sample['missing']}, recorded USD {sample['cost']:.8f}")


def ranges(groups):
    rows = []
    passed = True
    for name in GROUPS:
        group = groups[name]
        a = group["caption"]
        n = group["rows"]
        below, above = (round(n*a[side][0]) for side in ("below","above"))
        inside = n - below - above
        coverage = inside/n
        require(math.isclose(coverage,a["coverage"][0]), "Non-integral coverage count")
        width, baseline = a["width"][0], group["zero"]["width"][0]
        passed &= .75 <= coverage <= .85 and width < baseline
        rows.append([name,inside,f"{coverage:.2%}", "[{:.2%}, {:.2%}]".format(*a["coverage"][1:]),
                     f"{width:.3f}", f"{baseline:.3f}", f"{1-width/baseline:.1%}",
                     f"{below/n:.1%}", f"{above/n:.1%}"])
    table(3,"Prediction ranges / nominal 80%, log widths",
          ["Group","Inside","Coverage","95% CI","Width","Baseline","Narrower","Below","Above"],rows)
    return passed


def trends(data):
    weekly = data["weekly"]
    require(len(weekly)==5 and all(len(x)==3 and all(0<=n<=10 for n in x) for x in weekly),
            "Expected five sets of top-ten hits")
    means = list(map(fmean,zip(*weekly)))
    dates = ["05 Aug", "12 Aug", "19 Aug", "26 Aug", "02 Sep"]
    rows = [[day,*hits] for day,hits in zip(dates,weekly)]
    rows.append(["Mean /10", *[f"{v:.2f}" for v in means]])
    rows.append(["95% CI", *["[{:.2f}, {:.2f}]".format(*v) for v in data["intervals"]]])
    table(4,"Trend Scout / weekly hits in 2019",["Date","LightGBM","Last month","Random"],rows)
    for name,base,bounds in zip(("last month","random"),means[1:],data["gains"]):
        print(f"Gain vs {name} {means[0]-base:+.2f} {interval(bounds,2)}")
    return means[0] > max(means[1:])


def auditor(data):
    draws = data["draws"]
    require(len(draws)==20 and {x[0] for x in draws}==set(range(1000,1020)), "Draw mismatch")
    rows = []
    for seed,*v in draws:
        require(len(v)==6 and all(0<=x<=m for x,m in zip(v,[3,4,3]*2)), "Invalid hit count")
        jump, detected = sum(v[:3]),sum(v[3:])
        rows.append([seed,*v[3:],detected,*v[:3],jump,detected-jump])
    averages = [fmean(col) for col in list(zip(*rows))[1:]]
    rows.append(["Mean",*[f"{v:.2f}" for v in averages]])
    table(5,"Campaign Auditor / top ten flags",
          ["Seed","Deletion /3","Swap /4","Spike /3","Total /10","Jump del","Jump swap","Jump spike","Jump /10","Gain"],rows)
    print("Seed 95% CI [{:.2f}, {:.2f}], creator 95% CI [{:.2f}, {:.2f}]".format(
        *data["intervals"]["auditor"],*data["creator_ci"]))
    print("Jump 95% CI by seed [{:.2f}, {:.2f}]. Paired gain {}.".format(
        *data["intervals"]["jump"], interval(data["intervals"]["gain"], 2)))
    return averages[3] >= 6 and averages[3] > averages[-2]


def spending(data):
    rows = []
    passed = True
    commentary = []
    for budget in ("1000000","600000"):
        plans = data[budget]
        require(set(plans)==set(MODES), "Missing scenario")
        totals = {}
        for mode in MODES:
            daily = plans[mode]["views"]
            require(len(daily)==5 and all(type(v) is int and v>=0 for v in daily),"Invalid plan results")
            totals[mode] = sum(daily)
            rows.append([str(int(budget)//100000)+"L",mode,*[f"{x:,}" for x in daily],f"{totals[mode]:,}"])
        full = totals["full"]
        passed &= full>max(totals["planner"],totals["followers"])
        commentary.append(f"INR {budget} stress protection {(totals['stress_full']-totals['stress_minus_auditor'])/1e6:+.2f}M views")
        for arm,base in [("full","planner"),("full","followers"),("stress_full","stress_minus_auditor")]:
            delta = totals[arm]-totals[base]
            commentary.append(f"INR {budget} {arm} vs {base}: {delta:+,} ({delta/totals[base]:+.2%}), "
                              f"{totals[arm]/totals[base]:.2f}x, 95% CI {interval(plans[base]['gain_ci'],0)}")
        commentary.append(f"INR {budget} minus_trend delta {totals['minus_trend']-full:.1f}, "
                          f"minus_intel delta {totals['minus_intel']-full:+,}")
    table(6,"Spending Plan / historical views per 28-day campaign",
          ["INR","Plan","05 Aug","12 Aug","19 Aug","26 Aug","02 Sep","Total"],rows)
    print(*commentary,sep="\n")
    return passed


def main():
    data = load()
    print("9472b46 | SHA-256 verified | Offline aggregate replay")
    print("Saved MAEs, widths and 95% intervals. Recomputed gains, counts, means and totals.")
    print("Intel intervals use 1,000 paired creator resamples. The same test period was seen earlier.")
    intel(data["intel"])
    paired(data["paired"])
    calibrated = ranges(data["intel"])
    trend_win = trends(data["trend"])
    audit_win = auditor(data["auditor"])
    planner_win = spending(data["spending"])
    marks = [pts for k,pts in (("seen",12),("unseen",6))
             if data["intel"][k]["gain_ci"][0]>0 and data["paired"][k]["gain_ci"]["gemini"][0]>0]
    marks.extend(pts for ok,pts in [(calibrated,4),(trend_win,4),(audit_win,4),(planner_win,10)] if ok)
    require(len(marks)==6,"Published full-credit thresholds failed verification")
    print(f"\nObjective estimate {sum(marks)}/40. Organisers decide official marks and eligibility.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        sys.exit(f"Verification failed: {exc}")
