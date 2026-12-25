# Stage 3 | PROVISIONAL development baselines

Approved split stage2-split-v2 at f2ebe30. Development creators 1,350. Excluded 150 unseen creators. Prefix coverage 16.7150% of reference channels. File order and full-development cohort selection can bias these comparisons. Original skipped and malformed counts are unavailable. Snapshot visibility is pending mentor review.

## Usual result

June 10 through July 7, 2019. Predict zero on the log scale. The median uses the latest ten posts at least seven days old. Training reference targets supply the empirical 10th and 90th percentiles. There were 14,684 eligible posts by 1,036 creators. MAE 0.780200, interval [-1.3593695112506725, 1.6643753526576677], coverage 85.56%, width 3.023745. Coverage exceeds the upper target of 85%. Results match the frozen baseline.

## Five development windows

| Date | Eligible | Under ten visible | Zero visible | Topics eligible | Hits / 10 | INR 1,000,000 views | INR 600,000 views |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019-06-10 | 378 | 9 | 4 | 80 | 3 | 936,718 | 306,812 |
| 2019-06-17 | 386 | 7 | 3 | 80 | 1 | 1,689,339 | 485,241 |
| 2019-06-24 | 382 | 9 | 3 | 80 | 0 | 1,445,474 | 476,633 |
| 2019-07-01 | 379 | 9 | 3 | 80 | 0 | 947,741 | 310,923 |
| 2019-07-08 | 380 | 6 | 3 | 80 | 1 | 13,375,741 | 516,465 |

Last-month growth averaged 1.00 hits against the challenge random expectation of 2. Vocabulary uses the 80 most frequent normalized training tags, counted once per post. This is a provisional topic set. At least ten prior posts in eight weeks are required. Rank by smoothed four-week growth. Use lexical ties.

Most-followed totals across overlapping windows: 18,395,013 and 2,096,074 views. The historical follower snapshot orders purchases. Spend, per-creator cap, minimum four creators, maximum three posts and large-channel limits were checked. The first purchased posts in each following 28 days provide evaluation outcomes only. The July 8 window ends August 4. Summing overlapping windows can repeat outcomes. Cumulative views reflect unequal time to grow.

## Corrected usual-result plan

The earlier planner applied the 30-post brief-fit window before looking up views. This hid older outcomes after upload bursts. Only brief fit and activity retain that window. Search all earlier posts at least seven days old, then take the latest ten. No fallback was enabled. Usual is the median, the low end uses the training 10th percentile, and publication chances are empirical frequencies over four prior 28-day blocks. Risk weight 0.25.

| Date | Eligible | Earlier false shortages | Usual views INR 1M | Usual views INR 600k | Creator median fallback | Band fallback |
|---|---:|---:|---:|---:|---:|---:|
| 2019-06-10 | 378 | 9 | 4,829,313 | 2,195,638 | 0 | 0 |
| 2019-06-17 | 386 | 7 | 3,305,674 | 1,620,280 | 0 | 0 |
| 2019-06-24 | 382 | 9 | 4,629,187 | 2,520,864 | 0 | 0 |
| 2019-07-01 | 379 | 9 | 3,830,668 | 1,882,580 | 0 | 0 |
| 2019-07-08 | 380 | 6 | 4,334,869 | 1,402,606 | 0 | 0 |

INR 1,000,000 across five overlapping windows produced 20,929,711 views on 71 purchased slots. Every slot used ten earlier visible results.

INR 600,000 across five overlapping windows produced 9,621,968 views on 59 purchased slots. Every slot used ten earlier visible results.

Earlier date-level shortfalls are preserved in before_history_fix.json. The per-creator ledger is in history.csv.

## Jump baseline

Development draws 0–19 only. Average 2.00/10 caught, including 0.55/3 spikes, 0.35/3 deletions and 1.10/4 swaps. Full histories through July 7 for this module only. Unrelated donor is approximated by a different dominant video category. Each score is the largest adjacent-pair minimum normalized by the altered history median. Zero median means positive outcomes have infinite ratio, zero has ratio zero. Draws are diagnostic. Official locked seeds remain unused.

## Deferred comparisons

The official 200-post language-model benchmark and unseen-creator evaluations require frozen final-test data. They remain deferred. No training or final-test run.

Reproduce with Python 3.11 from the project root using python -m stage3.baselines. The adjacent scores.json includes every draw and plan.