# Stage 20E | Engagement timing audit

**PROVISIONAL · development only · 16.715% YouNiverse channel prefix.**

**Hold promotion.** The archive has no timestamped engagement values that meet the seven-day rule. Using the later snapshot would expose the model to likes and dislikes accumulated after the decision. The historical seven-day assumption for views does not establish when these engagement counts were observable.

## Data audit

The verified development projection identified 573,681 posts from 1,350 creators before July 8, 2019. An exact ID, creator and upload-date lookup in the pre-cutoff structural index selected the archive positions. The audit skipped intervening gzip records, decoded only the selected positions and retained only aggregate counts. Crawl dates ranged from October 29 through November 23, 2019.

| Field | Valid | Missing or null | Valid zeros | Observed by day seven | Observed before July 8 |
|---|---:|---:|---:|---:|---:|
| Likes | 557,118 (97.11%) | 16,563 (2.89%) | 14,713 | 0 | 0 |
| Dislikes | 557,118 (97.11%) | 16,563 (2.89%) | 125,694 | 0 | 0 |

Each of the three spike generators multiplies views by five inside a half-open 14-day interval and retains the post ID. Engagement lookups use that ID independently. This is a synthetic view-only attack assumption. It cannot establish how real purchased engagement behaves.

The research extractor checks original publication and observation dates before computing centered 31-post log residuals, local MAD variance plus the inverse-count floor, Gaussian likelihood ratios for 2×, 3×, 5× and 8× shifts and a 14-day ratio contrast against 28-day flanks. Only synthetic fixtures exercised these signals. Eligible historical pairs are required to fit an engagement model.

## Matched development benchmark

The four-class LightGBM control used 720 training, 180 calibration and 450 validation creators. The validation set used seeds 0–99. The calibration step fits the probability of any alteration. Intervals use 10,000 draw resamples with seed 42.

| Model | Inflated /3 | Deleted /3 | Swapped /4 | Total /10 | 95% CI |
|---|---:|---:|---:|---:|---|
| Active 17D-v2, refit | 0.69 | 2.91 | 3.97 | 7.57 | 7.43–7.71 |
| 19A component, previously reported | 0.70 | 2.92 | 3.97 | 7.59 | 7.46–7.73 |
| 20E | — | — | — | Ineligible | — |

The control missed 231 spikes, 9 deletions and 3 swaps. Mean within-draw ROC AUC was 0.903875. Clean false-positive rate was 6.075%. At the active deletion and swap rates the 8.65 gate requires 1.77 spike hits per draw.

## Stage 17E stress replay

The five tuning dates use overlapping windows. The replay used the existing cross-fitted 17E inputs, 17A delivery, 10% downside penalty, 0.81 audit threshold and matched altered creators. Altered creators earn zero views. The 20 allocations passed the existing constraint verifier.

| Budget | Active Auditor | Without Auditor | Protected views |
|---|---:|---:|---:|
| ₹6 lakh | 9,055,170 | 8,908,569 | +146,601 |
| ₹10 lakh | 30,014,335 | 24,478,694 | +5,535,641 |

All of the smaller-budget gain came from June 17. Removing July 8 changes the larger-budget gain to a loss of 209,441 views. These are control results only. Candidate stress protection remains unmeasured.

On the prepared development machine, run `python -B -m eval.engagement_audit20` for the aggregate archive check and `python -B -m eval.engagement20` for the views-only control. The feature and injection tests are in `tests/models/test_engagement20.py`.
