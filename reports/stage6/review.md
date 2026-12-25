# Stage 6 development review — PROVISIONAL

Prefix coverage 16.7150%. Collection-window ruling pending. Development only. The 150 unseen creators and final seeds remain sealed.

## Topic forecasts

Weekly counts use publications strictly before the origin. Historical training vocabularies are selected as of their own origin. Both models use only previously completed 28-day labels; the tuning-period fits and model choice are locked at June 10. Ridge supplied the Intel feature based on earlier completed origins.

| Date | Eligible | Ridge | LightGBM | Last-month | Random |
|---|---:|---:|---:|---:|---:|
| 2019-06-10 | 80 | 1 | 5 | 3 | 4 |
| 2019-06-17 | 80 | 5 | 5 | 1 | 1 |
| 2019-06-24 | 80 | 2 | 3 | 0 | 2 |
| 2019-07-01 | 80 | 5 | 6 | 0 | 0 |
| 2019-07-08 | 80 | 5 | 4 | 1 | 2 |

## Intel feature ablation

Each fit adds one dated topic score to the existing feature matrix. Caption uses mean forecast over matched title topics. Plan uses a topic-frequency-weighted forecast over earlier posts. Missing matches or insufficient forecast history receive a neutral zero log-growth score. Full and three-to-nine-post training copies match Stage 5. Predictions here use ten visible posts. Coverage uses raw tuning quantiles. The separate final interval corrections end July 28.

| Mode | Posts | Nonzero topic scores | No-trend MAE | Full MAE | Paired MAE gain [95% CI] | Coverage, no-trend / full | Width, no-trend / full |
|---|---:|---:|---:|---:|---|---|---|
| plan | 14684 | 9881 | 0.76671 | 0.76735 | -0.00064 [-0.00170, 0.00026] | 82.61% / 82.77% | 2.6578 / 2.6585 |
| caption | 14684 | 9462 | 0.76469 | 0.76449 | 0.00020 [-0.00037, 0.00085] | 82.58% / 82.55% | 2.6563 / 2.6562 |

Positive gain means lower MAE with the topic feature. Intervals resample whole creators in 1,000 paired draws. Weekly MAE and remaining bootstrap metrics are in intel.json.

## Spending replay

Cap 99%, risk penalty 0.10. Both variants solve the same budgets with the frozen publication probabilities, eligible creators and limits. Full estimates its own forward residual correction. All five 28-day windows overlap their neighbors by 21 days.

| Date | INR budget | No-trend views | Full views | Difference |
|---|---:|---:|---:|---:|
| 2019-06-10 | 600,000 | 2,109,028 | 2,109,028 | +0 |
| 2019-06-10 | 1,000,000 | 3,439,443 | 3,439,443 | +0 |
| 2019-06-17 | 600,000 | 1,888,127 | 1,888,127 | +0 |
| 2019-06-17 | 1,000,000 | 3,305,674 | 3,305,674 | +0 |
| 2019-06-24 | 600,000 | 2,196,955 | 2,196,955 | +0 |
| 2019-06-24 | 1,000,000 | 4,203,977 | 4,203,977 | +0 |
| 2019-07-01 | 600,000 | 1,942,824 | 1,942,824 | +0 |
| 2019-07-01 | 1,000,000 | 3,838,586 | 10,146,299 | +6,307,713 |
| 2019-07-08 | 600,000 | 1,402,606 | 1,402,606 | +0 |
| 2019-07-08 | 1,000,000 | 3,291,051 | 3,291,051 | +0 |
| **Five-window total** | **600,000** | **9,539,540** | **9,539,540** | **+0** |
| **Five-window total** | **1,000,000** | **18,078,731** | **24,386,444** | **+6,307,713** |

## Auditor

Each of 100 matched draws contains three spikes, three deletions and four swaps among 50 creators. The two methods each flag ten. The percentile reference uses clean histories ending a year earlier. Gap scoring includes observation-window edges, so naturally late arrivals or early departures can also score highly. Title swaps use cosine similarity against earlier title word counts.

| Method | Spikes | Deletions | Swaps | Hits | False positives |
|---|---:|---:|---:|---:|
| jump | 0.57 | 0.54 | 1.11 | 2.22 | 7.78 |
| auditor | 0.61 | 2.33 | 2.86 | 5.80 | 4.20 |

The revised Auditor missed the 6/10 development gate. The same development draws informed the revision. See auditor.json for seed-bootstrap intervals and auditor_misses.json for the original missed cases. The final seeds remain sealed.

## Human annotation pending

Give each reviewer an independent copy of brief_titles.csv. For each row mark gaming-headset relevance and violence/adult content separately. Resolve disagreements after both reviewers finish. Preserve row order and the original three columns when returning labels. The 100-title calibration and 100-title audit subsets use disjoint creators. The stratified sample enriches potential positives; use sampling weights for population estimates. The 40% relevance and 10% exclusion rules remain frozen.

## Reproduce

From the repository root with the Stage 5 Python 3.11 environment and verified exports, run the stage6 modules in order: topics, scout, join, intel, auditor, blind, verify, review. Run python -m unittest discover -s tests -p test_stage6.py. The saved fits are under work/stage6.

The models directory contains the locked Ridge scaler and weights, the LightGBM topic comparator and the six fitted Intel quantile models. intel.json contains the interval and residual corrections. The historical plan replay used the precommitted 15-leaf setting; production Intel used the frozen Stage 5 model-choice settings.
