# Stage 19B | Matching unfamiliar captions

**PROVISIONAL · development only · 16.715% YouNiverse channel prefix. Keep 18A active.** No new independent final score is claimed. The original proxy panel has been used in earlier development comparisons.

## Matched comparison

The fixed comparison averaged the original 18A median with a new absolute-error LightGBM forecast. The additional features compare character trigrams, normalized title openings and endings, length and weekday with up to 400 posts from the same creator. Similarity weights decay over 120 days. Every match must be at least seven days old. Neither creator IDs nor future engagement are model inputs.

Training labels end June 2. The proxy panel excludes 135 creators from fitting and calibration. Of those, 100 had eligible posts. Seen performance is a same-creator chronological safety check. MAE uses June 10–July 7. Only June 10–23 seen rows calibrate bounds for July 1–7. Both models use identical endpoints, with the new median clipped inside the original quantiles.

| Panel | Posts | Usual MAE | 18A MAE | 19B MAE | 19B lift vs usual (95% CI) | MAE saved vs 18A (95% CI) | July coverage / width |
|---|---:|---:|---:|---:|---:|---:|---:|
| Seen | 13,323 | .78534 | .62696 | .61988 | 21.07% [18.66, 23.35] | .00708 [.00430, .01041] | 80.58% / 2.062 |
| Proxy | 1,361 | .72991 | .63291 | .62882 | 13.85% [8.59, 19.64] | .00409 [−.00258, .01148] | 81.46% / 2.070 |

The target requires proxy MAE ≤ .58393. The remaining gap is .04489. Intervals use 1,000 paired creator resamples with seed 42. Proxy improvement remains uncertain. Coverage uses 3,197 seen and 356 proxy posts.

## Creator-disjoint feature checks

Three separate panels exclude the original proxy roster and each other. Each assigns 270 creators to fitting, 45 to calibration and 90 to evaluation. Both arms omit shared vocabulary, SVD and pooled history caches. They share smaller 28-leaf quantile models and differ in the features of the absolute-error component. These checks isolate the feature effect, so their controls differ from full 18A.

| Panel | Scored creators / posts | Control MAE | Candidate MAE | Lift vs usual | July coverage, both arms |
|---|---:|---:|---:|---:|---:|
| A | 72 / 1,095 | .63711 | .62769 | 22.67% | 85.71% |
| B | 65 / 1,153 | .78299 | .76468 | 19.03% | 83.97% |
| C | 69 / 1,001 | .56030 | .55524 | 12.97% | 85.77% |

All three smaller controls improved on MAE. Two panels exceeded the 85% upper coverage target in both arms. Do not choose a blend weight or alter calibration using those evaluation outcomes.

## Reproduction

On the prepared development checkout with the verified 18A caches, run the following in order.

    python -B -m eval.local19
    python -B -m eval.intel19

Research outputs remain under work/research19. Neither command changes serving weights.
