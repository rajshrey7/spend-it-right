# ₹6,00,000 visibility diagnostic · PROVISIONAL

Development creators only · 16.715% prefix coverage · 2019 · overlapping 28-day windows

**June 24 turns the 14-day result negative.** Omitting it changes −422,869 to +126,997. **June 17 supplies 98.0% of the seven-day lead.** Its +1,333,738 leaves only +27,355 across the other four dates.

This read-only reconstruction follows [eval.visibility](../../eval/visibility.py) at `0bf6487`. The full arm uses the original deterministic MatchedReview. The official comparator removes all three agents and uses the latest ten visible outcomes and baseline range. Both use the same lag, publication model, budget and solver. Frozen weights stay fixed. The new interactive Gemini receipts play no role here. All twenty realized totals match [visibility.json](visibility.json).

## Realized views

| Plan date | 7d full | 7d official | Difference | 14d full | 14d official | Difference |
|---|---:|---:|---:|---:|---:|---:|
| 2019-06-10 | 1,978,987 | 2,109,028 | -130,041 | 2,037,343 | 2,195,638 | -158,295 |
| 2019-06-17 | 2,954,018 | 1,620,280 | +1,333,738 | 1,580,655 | 1,620,280 | -39,625 |
| 2019-06-24 | 2,564,746 | 2,520,864 | +43,882 | 1,770,050 | 2,319,916 | -549,866 |
| 2019-07-01 | 1,747,333 | 1,882,580 | -135,247 | 2,485,744 | 1,930,331 | +555,413 |
| 2019-07-08 | 1,651,367 | 1,402,606 | +248,761 | 1,172,110 | 1,402,606 | -230,496 |
| Total | 10,896,451 | 9,535,358 | +1,361,093 | 9,045,902 | 9,468,771 | -422,869 |

## Why the allocations diverged

- **Rank and cap.** C1288 ranked first or second by full first-slot risk-adjusted views per rupee on every date. The deterministic review limited it to one post. The official planner bought slots 2–3 on all five dates, totaling 1,442,487 views under either lag. These common differences explain exposure to the cap. They cancel when comparing the two lags.
- **June 24 at 14 days.** C0716 ranked fourth in full and eighth in official. Its three published posts earned 138,243 against about 1,147,800 forecast. The same ₹1,20,000 bought C1288 slots 2–3 (562,606) and C0906 slot 3 (125,503) in official. All six posts published. The shortfall was realized performance. At seven days, C0501 slot 1 supplied 754,473 and C0275 slots 1–3 supplied 124,119, helping reverse the sign.
- **June 17 at seven days.** C0247 ranked 11th in full and 28th in official. Slot 1 earned 1,085,827 against 253,092 expected, about 81.4% of that day's net lead. C0716 and C0275 contributed another 493,198 combined. At 14 days neither method bought C0247 that day. The two arms both bought C0230 slot 1 and only full gave up C0906 slot 3. These are constrained portfolio changes, so rank alone does not determine selection.
- **Missed publications.** On July 8 at 14 days, full bought C0247 slots 1–3 (rank 6 vs 24), all unpublished despite about 984,753 forecast views. Official also missed C0882 slot 3 but collected 230,496 from C1288 slots 2–3. At seven days C0247 missed both purchased slots on July 1. C0882 slot 3 missed in both arms on June 17 and 24 under both lags. A missed slot contributes zero realized views. Its forecast is never subtracted again.
- **Offsets.** C0501 slot 1 earned 798,655 on July 1 at 14 days. At seven days C0962 slot 1 earned 479,257 on July 8. Without June 17 the seven-day differences sum to −130,041 + 43,882 − 135,247 + 248,761 = +27,355.

## Exact slot reconciliation

Each entry gives pseudonym, publication slot and realized views. Shared slots cancel. A range sums consecutive slots, and *miss* means `published=0` from the outcome list length. Read ranks above as within-date first-slot ranks before caps. Forecasts are publication weighted. The same post can appear at different slot indices across overlapping windows.

| Lag | Date | Full only | Official only |
|---|---|---|---|
| 14d | 06-10 | C0230 #1 · 570,627<br>C0248 #1–3 · 144,967<br>C0520 #1 · 34,163 | C0010 #1 · 657,237<br>C1288 #2–3 · 250,815 |
| 14d | 06-17 | C0716 #1–3 · 310,055 | C0906 #3 · 146,601<br>C1288 #2–3 · 203,079 |
| 14d | 06-24 | C0716 #1–3 · 138,243 | C0906 #3 · 125,503<br>C1288 #2–3 · 562,606 |
| 14d | 07-01 | C0501 #1 · 798,655 | C0330 #1 · 47,751<br>C1288 #2–3 · 195,491 |
| 14d | 07-08 | C0247 #1–3 · *miss* | C0882 #3 · *miss*<br>C1288 #2–3 · 230,496 |
| 7d | 06-10 | C0716 #1–3 · 321,722 | C0906 #3 · 200,948<br>C1288 #2–3 · 250,815 |
| 7d | 06-17 | C0247 #1 · 1,085,827<br>C0275 #1–3 · 183,143<br>C0716 #1–3 · 310,055 | C0230 #1 · 42,208<br>C1288 #2–3 · 203,079 |
| 7d | 06-24 | C0275 #1–3 · 124,119<br>C0501 #1 · 754,473 | C0906 #2–3 · 272,104<br>C1288 #2–3 · 562,606 |
| 7d | 07-01 | C0247 #1–2 · *miss*<br>C0248 #1–3 · 60,244 | C0882 #3 · *miss*<br>C1288 #2–3 · 195,491 |
| 7d | 07-08 | C0962 #1 · 479,257 | C0882 #3 · *miss*<br>C1288 #2–3 · 230,496 |
