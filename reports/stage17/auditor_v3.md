# Stage 17D-v3 | Can a local spike detector improve the top ten?

PROVISIONAL · development only · YouNiverse channel prefix 16.715%

**Keep v2.** Both flanks together recovered five extra spikes in 100
matched draws but lost two deletions. The net gain was 0.03 per draw
[−0.07, +0.13]. On the additional check the gain was 0.16 [0.06, 0.26],
but three fewer swaps were caught. Neither meets the no-regression rule.
The ten-post variant led on matched total by just one hit over both
flanks. No variant reached 8.50.

## Same 450 evaluation creators

| Variant | Spike /3 | Delete /3 | Swap /4 | Total /10 [95% CI] | AUC | Clean FPR | P@10 | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical reference | 0.59 | 2.20 | 3.09 | 5.88 [5.67, 6.09] | — | 10.300% | 58.8% | — |
| v1 | 0.63 | 2.90 | 3.97 | 7.50 [7.37, 7.64] | 0.8995 | 6.250% | 75.0% | 0.08409 |
| v2 reproduced | 0.69 | 2.91 | 3.97 | 7.57 [7.43, 7.71] | 0.9039 | 6.075% | 75.7% | 0.06740 |
| v3 noisy-OR, six | 0.72 | 2.90 | 3.97 | 7.59 [7.45, 7.73] | 0.9125 | 6.025% | 75.9% | 0.06701 |
| v3 noisy-OR, ten | 0.75 | 2.89 | 3.97 | 7.61 [7.47, 7.76] | 0.9111 | 5.975% | 76.1% | 0.06683 |
| v3 noisy-OR, both | 0.74 | 2.89 | 3.97 | 7.60 [7.46, 7.75] | 0.9138 | 6.000% | 76.0% | 0.06645 |
| v3 logistic, both | 0.34 | 2.93 | 3.99 | 7.26 [7.14, 7.38] | 0.9004 | 6.850% | 72.6% | 0.07569 |

The original percentile reference and v1 come from the earlier reports.
The original reference included earlier records from validation creators,
so it is historical context only. Its AUC was unavailable. No new fit
used that reference. Logistic stacking preserved deletion and swap hits
but lost 35 spikes against v2, for a paired total change of −0.31
[−0.45, −0.17]. Improved AUC does not ensure better top-ten decisions.

## Additional 180 evaluation creators

| Variant | Spike /3 | Delete /3 | Swap /4 | Total /10 [95% CI] | AUC | Clean FPR | P@10 | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 refit | 0.60 | 2.93 | 3.93 | 7.46 [7.32, 7.60] | 0.8980 | 6.350% | 74.6% | 0.06698 |
| v3 noisy-OR, six | 0.73 | 2.98 | 3.90 | 7.61 [7.47, 7.76] | 0.9034 | 5.975% | 76.1% | 0.06903 |
| v3 noisy-OR, ten | 0.69 | 2.98 | 3.90 | 7.57 [7.42, 7.72] | 0.9057 | 6.075% | 75.7% | 0.06763 |
| v3 noisy-OR, both | 0.74 | 2.98 | 3.90 | 7.62 [7.47, 7.77] | 0.9076 | 5.950% | 76.2% | 0.06720 |
| v3 logistic, both | 0.47 | 2.95 | 3.97 | 7.39 [7.27, 7.51] | 0.8944 | 6.525% | 73.9% | 0.07497 |

## Design

The primary candidate uses both flank sizes and noisy-OR. The alternatives
are six posts per side, ten per side, and logistic stacking of the three
calibrated log odds. Keep v2 if a candidate loses deletion or swap hits
against its matched v2 control. Assess the 8.50 target separately.
No score is used to change a planner setting.

| Fold | Fit | Specialist calibration | Logistic stacking | Evaluation |
|---|---:|---:|---:|---:|
| Matched | 720 | 90 | 90 | 450 |
| Additional check | 540 | 90 | 90 | 180 |

The check removes 180 creators from the original 720 before fitting again
(seed 1703). It never reuses the matched validation group. The check creators
were previously development training examples, so this is a split sensitivity
check. Each fit, calibration, stacking and evaluation group draws its own
swap donors. Both folds use the existing draws generator with seeds 0–99.
The v2 control retains all 180 calibration creators and uses no stacking.

For each complete 14-day window with at least two posts, use the available
six or ten nearest posts on each side. Skip windows with no outside posts.
A one-sided boundary uses its available flank. Each post contributes
`abs(d) - abs(d - ln(5))`, where d is log1p views centered on the pooled
flank median. The maximum single contribution is ln(5). The local scale
averages the MAD and half-IQR estimates divided by ln(2), floored at 0.20.
Use exact order statistics and compare the strongest normalized sum to the
strongest window starting at least 14 days away. This targets the stated
synthetic multiplier. Performance on different manipulations is unknown.

Three one-vs-rest LightGBM models use class weights for the 40/3/3/4 draw.
Only the spike model receives the new features. Deletion and title-swap
models use unchanged v2 inputs. Their binary training objective and the
competition for ten ranks can still change hits. Noisy-OR combines calibrated
probabilities under an independence approximation. The logistic alternative
learns nonnegative weights on separate creators. Brier score measures squared
probability error under the synthetic prevalence, not real-world fraud risk.

Intervals resample 100 whole draws 10,000 times with seed 42. Paired
differences use the same resampled indices. Creators recur across draws,
so these intervals condition on a single partition. AUC is the average
within-draw altered-versus-clean ROC AUC, giving ties half credit. FPR
counts clean flags among 4,000 clean appearances. Precision is hits / 1,000.

## Reproduction

Run from the prepared development projection. Models stay in memory.
Only aggregate summaries are written under work/research17.

    python -B -m eval.auditor_v3
    python -B -m eval.auditor_v3 --fresh
    python -B -m pytest -q tests app/app.py

Tools used were Python, PyArrow, NumPy, SciPy, LightGBM, pytest and OpenAI Codex.
