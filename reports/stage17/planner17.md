# Stage 17E | Spending planner on five development dates

**PROVISIONAL · 16.715% YouNiverse channel prefix · research only**

Existing evaluation results were known before this research. These five
overlapping, 28-day tuning windows cannot establish a new competition score.
The historical snapshot assumes a seven-day lag and a September 29, 2019
anchor despite collection from October 29 to November 23. Past posts suggest
but do not prove future results.

**Keep as an experiment.** The refined policy beat both baselines on both
totals. Against the original full system it gained 2,431,040 at ₹10L but
lost 1,115,128 at ₹6L. At ₹6L its lead over agent-free disappears when
June 17 or June 24 is removed. The ₹10L clean lead holds in every omission.
The Auditor's ₹10L stress gain becomes a loss of 209,441 without July 8.
All of its ₹6L stress gain came from June 17.

The delivery gate retained 17A (+270,331 and +1,536,948 clean views).
It also lost 147,712 stress views at ₹6L relative to original delivery.
Alpha 1 means no shrinkage. The coarse 0.90 search selected alpha 0.25,
10% downside and learned delivery, earning 9,535,358 and 24,791,518.
That tied the smaller agent-free total. The refined result is a second
tuning search, not a confirmation on independent data.

## Tuning results

Selected alpha 1, downside penalty 10%, exclusion threshold 0.81 and 17A weekly publication probabilities. All 1,510 plans passed budget and four limits (at least four creators, at most two creators with at least 1M followers, up to three slots each and at most 35% of budget per creator). Counts include repeated orders across configurations.

| System | ₹6L clean | ₹10L clean | ₹6L stress | ₹10L stress |
|---|---:|---:|---:|---:|
| original | 10,896,451 | 29,940,481 | — | — |
| agent free | 9,535,358 | 20,656,654 | — | — |
| followers | 2,096,074 | 18,395,013 | — | — |
| full | 9,781,323 | 32,371,521 | 9,055,170 | 30,014,335 |
| minus auditor | 9,781,323 | 32,371,521 | 8,908,569 | 24,478,694 |
| without 17a | 9,510,992 | 30,834,573 | 9,202,882 | 29,594,450 |
| with 17a | 9,781,323 | 32,371,521 | 9,055,170 | 30,014,335 |
| minus intel | 9,535,358 | 26,559,459 | 8,621,038 | 25,752,190 |
| minus trend | 9,781,323 | 32,371,521 | 9,055,170 | 30,014,335 |

| Plan date | Budget | Followers | Agent-free | Original | 17E | Stress on | Stress off |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019-06-10 | ₹6L | 306,812 | 2,109,028 | 1,978,987 | 1,840,784 | 1,840,784 | 1,840,784 |
| 2019-06-10 | ₹10L | 936,718 | 4,742,703 | 3,018,022 | 3,494,391 | 2,839,717 | 2,285,344 |
| 2019-06-17 | ₹6L | 485,241 | 1,620,280 | 2,954,018 | 1,888,127 | 1,546,567 | 1,399,966 |
| 2019-06-17 | ₹10L | 1,689,339 | 3,119,227 | 2,998,287 | 4,663,268 | 3,121,858 | 3,076,906 |
| 2019-06-24 | ₹6L | 476,633 | 2,520,864 | 2,564,746 | 3,044,565 | 2,843,617 | 2,843,617 |
| 2019-06-24 | ₹10L | 1,445,474 | 4,629,187 | 4,193,596 | 4,193,596 | 4,193,596 | 5,002,362 |
| 2019-07-01 | ₹6L | 310,923 | 1,882,580 | 1,747,333 | 1,605,241 | 1,421,596 | 1,421,596 |
| 2019-07-01 | ₹10L | 947,741 | 3,830,668 | 10,048,096 | 10,160,800 | 9,999,698 | 9,999,698 |
| 2019-07-08 | ₹6L | 516,465 | 1,402,606 | 1,651,367 | 1,402,606 | 1,402,606 | 1,402,606 |
| 2019-07-08 | ₹10L | 13,375,741 | 4,334,869 | 9,682,480 | 9,859,466 | 9,859,466 | 4,114,384 |

| 17E minus reference | Budget | Five dates | Omit Jun 10 | Jun 17 | Jun 24 | Jul 1 | Jul 8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| agent free | ₹6L | +245,965 | +514,209 | -21,882 | -277,736 | +523,304 | +245,965 |
| original | ₹6L | -1,115,128 | -976,925 | -49,237 | -1,594,947 | -973,036 | -866,367 |
| Auditor off (stress) | ₹6L | +146,601 | +146,601 | 0 | +146,601 | +146,601 | +146,601 |
| agent free | ₹10L | +11,714,867 | +12,963,179 | +10,170,826 | +12,150,458 | +5,384,735 | +6,190,270 |
| original | ₹10L | +2,431,040 | +1,954,671 | +766,059 | +2,431,040 | +2,318,336 | +2,254,054 |
| Auditor off (stress) | ₹10L | +5,535,641 | +4,981,268 | +5,490,689 | +6,344,407 | +5,535,641 | -209,441 |

- ₹6L stress spend on altered creators was ₹196,000 with the Auditor and ₹264,000 without.
- ₹10L stress spend on altered creators was ₹220,000 with the Auditor and ₹604,000 without.

| Threshold | Natural flags / 1905 | Altered flags / 368 still eligible |
|---|---:|---:|
| 0.5 | 52 | 251 |
| 0.65 | 37 | 228 |
| 0.8 | 20 | 174 |
| 0.81 | 18 | 171 |
| 0.82 | 13 | 165 |
| 0.83 | 9 | 154 |
| 0.84 | 8 | 146 |
| 0.85 | 3 | 137 |
| 0.86 | 3 | 131 |
| 0.87 | 0 | 117 |
| 0.88 | 0 | 108 |
| 0.89 | 0 | 94 |
| 0.9 | 0 | 80 |
| 0.95 | 0 | 41 |
| 0.99 | 0 | 0 |

## Full tuning grid at 0.81

Stress deltas compare Auditor on minus off. The final column is the worst of ten four-date gains against agent-free across both budgets.

| Alpha | Risk | 17A | ₹6L | ₹10L | Stress Δ ₹6L | Stress Δ ₹10L | Worst omission |
|---|---:|---|---:|---:|---:|---:|---:|
| 0.25 | 5% | no | 9,535,358 | 18,874,212 | 0 | +3,114,348 | -11.12% |
| 0.25 | 5% | yes | 9,535,358 | 24,791,518 | 0 | +3,306,373 | -9.40% |
| 0.25 | 10% | no | 9,535,358 | 18,874,212 | 0 | +3,114,348 | -11.12% |
| 0.25 | 10% | yes | 9,535,358 | 24,791,518 | 0 | +3,306,373 | -9.40% |
| 0.25 | 25% | no | 9,535,358 | 18,702,703 | 0 | +3,114,348 | -11.97% |
| 0.25 | 25% | yes | 9,535,358 | 26,577,618 | -223,820 | +311,226 | 0.00% |
| 0.4 | 5% | no | 9,535,358 | 17,376,639 | 0 | +3,082,557 | -19.33% |
| 0.4 | 5% | yes | 9,535,358 | 23,293,945 | -223,820 | +2,032,176 | -18.14% |
| 0.4 | 10% | no | 9,286,453 | 17,289,335 | 0 | +3,169,861 | -19.85% |
| 0.4 | 10% | yes | 9,535,358 | 23,293,945 | -223,820 | +1,393,185 | -18.14% |
| 0.4 | 25% | no | 9,286,453 | 17,698,138 | 0 | +1,906,208 | -16.87% |
| 0.4 | 25% | yes | 9,535,358 | 23,053,151 | -223,820 | +1,192,237 | -19.57% |
| 0.55 | 5% | no | 9,554,300 | 24,493,569 | 0 | +2,120,020 | -15.17% |
| 0.55 | 5% | yes | 9,554,300 | 23,092,997 | +44,027 | +1,192,237 | -19.33% |
| 0.55 | 10% | no | 9,554,300 | 24,404,847 | 0 | +2,120,020 | -15.69% |
| 0.55 | 10% | yes | 9,554,300 | 23,053,151 | +44,027 | +1,192,237 | -19.57% |
| 0.55 | 25% | no | 9,554,300 | 17,698,138 | 0 | +1,279,541 | -16.87% |
| 0.55 | 25% | yes | 9,554,300 | 23,032,661 | +44,027 | +1,453,224 | -19.69% |
| 0.75 | 5% | no | 9,835,721 | 24,412,632 | +171,509 | +1,215,996 | -15.65% |
| 0.75 | 5% | yes | 10,100,483 | 25,033,449 | +44,027 | +1,293,479 | -11.61% |
| 0.75 | 10% | no | 9,865,160 | 24,412,632 | 0 | +1,215,996 | -15.65% |
| 0.75 | 10% | yes | 10,100,483 | 25,033,449 | +44,027 | +1,899,206 | -11.61% |
| 0.75 | 25% | no | 9,865,160 | 24,404,847 | 0 | +1,362,328 | -15.69% |
| 0.75 | 25% | yes | 10,036,669 | 24,501,578 | +126,814 | +1,440,643 | -14.77% |
| 1 | 5% | no | 9,433,915 | 30,834,573 | +124,119 | +5,579,411 | -4.78% |
| 1 | 5% | yes | 9,781,323 | 32,371,521 | +146,601 | +5,585,861 | -3.96% |
| 1 | 10% | no | 9,510,992 | 30,834,573 | +124,119 | +5,579,411 | -3.69% |
| 1 | 10% | yes | 9,781,323 | 32,371,521 | +146,601 | +5,535,641 | -3.96% |
| 1 | 25% | no | 9,510,992 | 25,101,841 | +124,119 | -188,680 | -11.55% |
| 1 | 25% | yes | 9,682,501 | 25,043,036 | +229,388 | -553,148 | -11.55% |
| adaptive | 5% | no | 9,865,160 | 24,244,011 | 0 | +1,416,897 | -16.65% |
| adaptive | 5% | yes | 10,036,669 | 25,026,264 | +146,601 | +318,097 | -11.65% |
| adaptive | 10% | no | 9,865,160 | 24,244,011 | 0 | +1,416,897 | -16.65% |
| adaptive | 10% | yes | 10,036,669 | 24,148,628 | +146,601 | +1,195,733 | -16.87% |
| adaptive | 25% | no | 9,865,160 | 24,244,011 | 0 | +1,365,875 | -16.65% |
| adaptive | 25% | yes | 10,036,669 | 24,207,433 | +146,601 | +1,722,888 | -16.87% |

## What the sharp cutoff catches

The coarse grid picked 0.90. Before completing the return comparison,
we examined 0.81–0.89 in 0.01 steps because 0.80 had 20 natural flags
and 0.90 had none. The same 1% rule picked 0.81. Its 18 natural flags
represent six distinct creators. This is an exploratory refinement on
the same five dates. Scores use synthetic priors, not real fraud rates.

| Alteration | Planted | Still eligible | Flagged at 0.90 | Flagged at 0.81 |
|---|---:|---:|---:|---:|
| Inflated views | 120 | 120 | 1 | 3 |
| Deleted history | 120 | 111 | 9 | 51 |
| Swapped titles | 141 | 137 | 70 | 117 |

At 0.81, 117 of 120 artificial spikes get past the exclusion rule.
Any gain on the mixed stress draw should not be read as protection
against view inflation specifically.

## How to read the comparisons

- Reference: the seven-day original visibility replay. Its offline review
  fixture, published rates, eligibility, nested slots and exact DP are
  unchanged. We checked all 30 date/budget/control totals against the saved
  replay. No Gemini requests. Active creators must have at least three
  uploads in 28 days, ten visible results, at least 40% topic relevance and
  at most 10% avoidance matches. Views require publication day + 7 < plan
  day. Unpublished slots and altered creators earn zero. Each plan is an
  independent replay, so totals can count the same publication more than once.
- Auditor: two creator folds of 675. Each uses only the opposite fold's 540
  fit and 135 calibration creators with views through June 2. Uses 17D-v2
  features, synthetic training and probability calibration. The v2 AUC and
  top-ten FPR from an earlier study do not measure planner performance.
  Exclude above or at a single cutoff, maximizing eligible alterations flagged
  subject to at most 1% flags on natural histories. Break ties by fewer
  natural flags, then higher cutoff. This replaces the old top-ten distrust
  cap. Natural histories have no planted changes, not verified fraud labels.
- Stress: one seeded draw per date (42 through 46), shared across both
  budgets and variants. Alter 20% of eligible creators rounded to the nearest
  person. Preserve the existing recipients and perturbation types. Replace
  cross-fold swap donors with same-fold donors, then rebuild history, delivery,
  Plan inputs, topic alignment and eligibility. Global topic forecasts are
  held fixed. Compare Auditor on/off on these identical altered pools.
- Intel: keep the existing Plan predictor per the 17C decision. With usual
  views U, location q50 and earlier out-of-fold adjustment S, let
  m = q50 + ln(S). Use E = max(0, (U + 1) exp(alpha m) − 1). Shift q10 by
  (alpha − 1)m to keep log downside distance constant and transform with the
  same U. Alpha 1 recovers all 1,905 original clean slot vectors at 10% risk
  before changing Auditor policy. Adaptive empirical Bayes uses a zero-centred
  prior and a noise proxy ((q50 − q10)/1.28155)² / 10. Estimate prior variance
  by averaging m² minus noise over active inputs, floored at 1e−8. Weight
  each m by prior variance divided by prior variance plus its noise. This
  approximation treats ten visible observations as independent.
- Maximize cumulative publication probability times E − lambda (E − L)
  per creator. Minus Intel substitutes usual views and the historical lower
  bound. Minus Auditor removes the risk exclusion. Minus Trend removes
  nominations for safety review. The offline fixture caps nominated creators
  with at least 7% avoidance matches to one slot. Trend never multiplies views.
- Select one setting across both budgets using original delivery probabilities.
  Prefer nonnegative stress gains at both budgets, then maximize the smallest
  relative gain over the agent-free baseline after omitting each date. Break
  ties by worst full-budget relative gain, proximity to 10% downside penalty,
  then grid order. Test the weekly 17A probabilities at that setting only
  for promotion. Require no clean loss at either budget and nonnegative stress
  gains at both. Weekly models use upload activity only and training targets
  through June 2. All candidate orders in the grid precede the outcome join.
  The grid, threshold, delivery gate and omission checks reuse tuning evidence.
  They are descriptive, not independent validation or predictions of future gains.

## Reproduce

From the prepared development workspace with the verified projection,
historical Plan and Trend files, snapshots and development labels, run

    python -B -m eval.planner17_inputs
    python -B -m eval.planner17
    python -B -m eval.planner17 --refine
    python -B -m pytest -q tests app/app.py

The input builder keeps fitted models in memory. Only local development
inputs and aggregate summaries are written to work/research17. Tools used
were Python, NumPy, PyArrow, SciPy, LightGBM, pytest and OpenAI Codex.
