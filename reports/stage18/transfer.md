# Stage 18B | Does text transfer help a new creator?

**PROVISIONAL · development only · reject both changes.** Retain 18A Caption and the 17E planner. No serving weights, policy, or test results changed. No provider calls.

## Caption

MAE is in log-ratio units. Lower is better. Percentages in parentheses measure improvement over predicting zero. Coverage and mean width use July 1–7 only.

| Model | Seen MAE | Proxy MAE | Seen coverage / width | Proxy coverage / width |
|---|---:|---:|---:|---:|
| Usual | .78534 | .72991 | — | — |
| 17C | .66189 (15.72%) | .67636 (7.34%) | 81.17% / 2.188 | 80.06% / 2.194 |
| 18A | .62696 (20.17%) | .63291 (13.29%) | 80.58% / 2.062 | 81.46% / 2.070 |
| 18B | .62565 (20.33%) | .63309 (13.27%) | 80.26% / 2.041 | 80.62% / 2.042 |

Paired 95% intervals for 18A error minus 18B error were [−.00015, .00273] seen and [−.00672, .00655] proxy. On 263 low-similarity proxy posts, lift moved from 2.53% to 2.82% (.88363 → .88103 MAE). The estimated .00260 saving has interval [−.00570, .01214]. On 473 medium-similarity posts, error increased .00406, enough to offset both the low and high similarity gains. No subgroup routing.

The nested comparison uses the existing 135 withheld creators, of whom 100 contributed 1,361 qualifying posts. Seen creators contributed 13,323 posts. Training ends June 2, 2019. Tuning spans June 10–July 7. Only seen June 10–23 outcomes enter rehearsal calibration. Paired intervals use 1,000 creator resamples with seed 42.

Three new creator-disjoint checks remove shared SVD and pooled vocabulary features to avoid exposure to the fresh holdouts. Within each group, a quarter of creators by randomized assignment are held out of the 28-leaf models and calibration. Both arms use the same local histories. All semantic donors come from other groups. This checks the transfer features in isolation, with smaller fits than the main comparison.

| Fold | Creators / posts | Local → transfer MAE | Transfer coverage / width |
|---|---:|---:|---:|
| A | 79 / 1,139 | .60179 → .59593 | 81.21% / 2.074 |
| B | 72 / 1,083 | .56671 → .56694 | 81.40% / 1.880 |
| C | 76 / 834 | .69586 → .68882 | 78.68% / 2.446 |

Word unigrams/bigrams, character 3–5 grams and tag unigrams use stateless hashing, block-specific TF-IDF and Ridge on clipped log ratios. Each creator group uses up to 45,000 sampled training donors per historical block, mature at least seven days before the earliest query in that block. The earliest block has no evidence and defaults to zero. Neighbor statistics use the top five positive title/tag TF-IDF cosine matches in that bank after common-term filtering. These are bounded searches. Format features include episode number, genre cues, punctuation, capitalization and parsed tag count. The preliminary separator heuristic miscounted 55,144 rows and was replaced by JSON parsing before reporting the comparison.

## Plan and spending

| Matched history-only fit | Seen MAE | Proxy MAE | Seen coverage / width | Proxy coverage / width |
|---|---:|---:|---:|---:|
| 9A specification | .76658 | .72397 | 81.04% / 2.542 | 81.18% / 2.538 |
| 18B | .76067 | .71535 | 80.70% / 2.496 | 83.43% / 2.516 |

The 9A refit excludes the same proxy creators. MAE saved has paired intervals [.00107, .01118] and [−.00234, .02012]. Added features measure momentum, dispersion, slopes, cadence and adjacent title/tag overlap across 5, 20 and 60 mature posts. Plan uses no proposed caption. Separate July 8–28 calibration on 9,942 seen rows required zero extra symmetric widening for both models. That correction never enters the earlier replay. No coverage is reported on its fitting rows.

### Realized views across five overlapping 28-day windows

| Budget / policy | Jun 10 | Jun 17 | Jun 24 | Jul 1 | Jul 8 | Sum |
|---|---:|---:|---:|---:|---:|---:|
| ₹6L most-followed | 306812 | 485241 | 476633 | 310923 | 516465 | 2096074 |
| ₹6L agent-free | 2109028 | 1620280 | 2520864 | 1882580 | 1402606 | 9535358 |
| ₹6L original b4a17b9 | 1978987 | 2954018 | 2564746 | 1747333 | 1651367 | 10896451 |
| ₹6L 17E | 1840784 | 1888127 | 3044565 | 1605241 | 1402606 | 9781323 |
| ₹6L 9A matched folds | 1860123 | 1924669 | 2926404 | 1605241 | 1402606 | 9719043 |
| ₹6L 18B | 1888242 | 1538013 | 4593426 | 1799793 | 1986502 | 11805976 |
| ₹10L most-followed | 936718 | 1689339 | 1445474 | 947741 | 13375741 | 18395013 |
| ₹10L agent-free | 4742703 | 3119227 | 4629187 | 3830668 | 4334869 | 20656654 |
| ₹10L original b4a17b9 | 3018022 | 2998287 | 4193596 | 10048096 | 9682480 | 29940481 |
| ₹10L 17E | 3494391 | 4663268 | 4193596 | 10160800 | 9859466 | 32371521 |
| ₹10L 9A matched folds | 3242472 | 4663268 | 5061736 | 10160800 | 3298836 | 26427112 |
| ₹10L 18B | 3398969 | 3040264 | 4125848 | 9999698 | 4345700 | 24910479 |

Leave-one-date-out 18B minus 17E in the same omission order as above:

- ₹6L +1,977,195 / +2,374,767 / +475,792 / +1,830,101 / +1,440,757.
- ₹10L −7,365,620 / −5,838,038 / −7,393,294 / −7,299,940 / −1,947,276.

July 8 accounts for 5,513,766 of the 7,461,042 lost at ₹10L. The new creator exclusions alone change the 9A replay substantially. Against matched folds, 18B still loses 1,516,633 views at ₹10L.

| 20% altered creators | With Auditor | Without | Protection |
|---|---:|---:|---:|
| ₹6L 17E | 9,055,170 | 8,908,569 | +146,601 |
| ₹6L 9A matched | 9,410,933 | 9,085,866 | +325,067 |
| ₹6L 18B | 11,102,366 | 11,375,888 | −273,522 |
| ₹10L 17E | 30,014,335 | 24,478,694 | +5,535,641 |
| ₹10L 9A matched | 24,069,926 | 23,393,275 | +676,651 |
| ₹10L 18B | 24,075,347 | 24,047,786 | +27,561 |

Both new replays exclude the scored creator group and proxy creators from Plan fitting. The pre-existing 17A delivery probabilities, 17D-v2 scores, 0.81 exclusion threshold, 10% risk penalty, historical smearing factors and solver remain fixed. These are component tests, not refits of the upstream systems. Planning requires outcomes strictly visible before each date. Altered slots earn zero. All 90 orders in each run passed all four limits. Original, agent-free, most-followed and 17E controls matched saved date totals exactly.

## Reproduction

Historical experiment only. At commit `16c2c43`, with 18A caches and verified 17E development inputs available, run these Python modules in order.

    python -B -m eval.semantic18b
    python -B -m eval.caption18b
    python -B -m eval.plan18b
    python -B -m eval.replay18b
    python -B -m eval.replay18b --control

Generated arrays stay under work/research18/b. Python, NumPy, SciPy, scikit-learn, LightGBM, PyArrow and pytest were used with OpenAI Codex. YouNiverse prefix coverage is 16.715%. The seven-day visibility assumption, cumulative counts, file-order bias and repeated development comparisons limit generalization. Past posts suggest but do not prove future results.
