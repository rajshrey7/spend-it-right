# Stage 19A | Views-only spike detection

**PROVISIONAL · development only · 16.715% channel prefix.** Earlier evaluation results were known. These are repeated development comparisons. No new independent score is claimed.

## Eligibility

The verified development posts contain channel, publication date, video ID, views, title, tags and category. No historical likes series is available there. [YouNiverse](https://github.com/epfl-dlab/YouNiverse) documents cumulative likes collected across multiple dates. The statement permits additional public data (p. 6) but limits information at prediction time (p. 12). Full-history audit instructions (p. 14) do not establish when individual likes were observable. No likes or mixed raw files were used.

## Protocol

Use 100 draws per partition, seeds 0–99. Matched uses 720 training, 180 calibration and 450 validation creators. Secondary refits with 540 training, 180 calibration and 180 validation creators. Validation creators are distinct across checks. Each fit excludes its own validation creators and their donor histories. The secondary check reuses some first-fit training creators, so do not pool the intervals.

Scan all qualifying 14-day starts. Estimate local variation from flanks of five and twenty posts per side, with shrinkage toward each creator's typical variation. Average heavy-tailed evidence across plausible lifts and starts. Train a binary spike classifier using those features alongside v2. The first candidate preserves high-confidence flags and reranks the rest. After seeing the matched trade-off, we tested replacing only part of the spike contribution. Both outputs are ranking scores. Unchanged deletion and swap features cannot guarantee unchanged top-ten hits.

| Cohort | Score | Spike /3 | Deleted /3 | Swap /4 | Total /10 (95% CI) | Clean FPR | Paired change vs v2 (95% CI) |
|---|---|---:|---:|---:|---:|---:|---:|
| matched | v2 | 0.69 | 2.91 | 3.97 | 7.57 [7.43, 7.71] | 6.075% | — |
| matched | adaptive | 0.89 | 2.72 | 3.93 | 7.54 [7.38, 7.70] | 6.150% | -0.03 [-0.16, +0.10] |
| matched | component | 0.70 | 2.92 | 3.97 | 7.59 [7.46, 7.73] | 6.025% | +0.02 [-0.05, +0.09] |
| secondary | v2 | 0.60 | 2.93 | 3.93 | 7.46 [7.32, 7.60] | 6.350% | — |
| secondary | adaptive | 0.76 | 2.71 | 3.93 | 7.40 [7.23, 7.58] | 6.500% | -0.06 [-0.19, +0.07] |
| secondary | component | 0.63 | 2.96 | 3.95 | 7.54 [7.40, 7.67] | 6.150% | +0.08 [+0.01, +0.15] |

Intervals use 10,000 paired draw resamples, seed 42. They describe draw variability conditional on these creators. Reproduce on the verified development checkout with `python -B -m eval.audit19`.

**Keep v2 in production.** Reranking lost deletion hits. The component variant preserved or improved both other categories on both panels, but the matched interval includes zero. It captured 70 of 300 spikes, well short of the 181 needed at its observed deletion and swap counts for 8.70.
