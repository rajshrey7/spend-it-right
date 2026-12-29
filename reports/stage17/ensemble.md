# Stage 17C · Caption and Plan forecast comparison

**PROVISIONAL · development only · 16.715% channel prefix**

Carry the 56-leaf Caption model forward for research. Keep the existing Plan
model. The blend lowered Plan error by only 0.10% and has no demonstrated
campaign benefit. Neither candidate is deployed. Earlier evaluation results
were known before this research began. These experiments cannot establish a
new competition score.

## How much did the estimates improve?

MAE is the mean absolute error in log view ratios. Lower is better. The gain
interval measures Stage 9A MAE minus candidate MAE on the same 14,684 posts
from 1,036 development creators. Intervals use 1,000 paired creator resamples
with seed 42 and no adjustment for multiple comparisons.

| Mode and model | Tuning MAE | 95% interval for gain | July 1–7 MAE | July coverage | Mean width |
|---|---:|---:|---:|---:|---:|
| Caption reference | 0.74937 | — | 0.74071 | 81.03% | 2.51568 |
| Caption 28 | 0.66523 | 0.07033 to 0.09918 | 0.64187 | 81.40% | 2.22087 |
| **Caption 56** | **0.66327** | **0.07303 to 0.10082** | 0.64167 | 81.03% | 2.19395 |
| Caption blend | 0.66395 | 0.07173 to 0.10027 | 0.64152 | 81.20% | 2.20741 |
| Plan reference (28) | 0.76270 | — | 0.75443 | 81.06% | 2.54035 |
| Plan 56 | 0.76206 | −0.00118 to 0.00226 | 0.75349 | 80.44% | 2.51359 |
| Plan blend | 0.76191 | 0.00004 to 0.00147 | 0.75372 | 80.69% | 2.52697 |

Most of the Caption gain came from recurring-title features. Increasing the
tree size and minimum leaf population together reduced MAE by a further
0.00196 versus Caption 28 (paired 95% interval 0.00016 to 0.00383).
The blend was marginally better on the July subset. That subset is part of
tuning and has already been used for diagnostics.

## Interval rehearsal

Training used 535,809 posts through June 2, 2019. Tuning ran June 10–July 7.
We fitted symmetric conformal widening on 7,406 posts from June 10–23, then
left seven days for visibility. Coverage and width use only the 3,553 posts
from July 1–7. All corrections were zero because the fitted quantile ranges
already covered enough calibration observations. All widths were below the
training baseline of 3.02374. Caption 56 missed 10.47% below and 8.50% above.
These are post-level ranges. They do not quantify total campaign risk.

## Reproduce on the prepared development machine

Use the [existing research setup](channel_history.md) with the Stage 9A
features and the Stage 17B text cache. If necessary, regenerate that cache
with `python -B -m eval.channel_history text`. No weekly archive is needed
for this comparison. Run `python -B -m eval.ensemble17` to print metrics and
write `work/research17/ensemble.json`. The command checks input hashes and
trains models in memory. It does not save weights or invoke release tooling.

Caption adds four similarity statistics over up to 50 mature past posts.
Plan receives only historical features. Each LightGBM candidate uses 120
rounds at 0.055 with quantiles 0.1, 0.5 and 0.9. Minimum leaf counts are 80
and 120 for 28 and 56 leaves respectively. Blends average the two sets of
ordered quantiles equally. The 28-leaf Plan reference reuses saved predictions.
The seven-day assumption and multi-date YouNiverse crawl still limit what can
be inferred. Past posts suggest but do not prove future results.

Tools used were Python, NumPy, LightGBM, the existing TF-IDF/SVD pipeline,
pytest and OpenAI Codex.
