# Stage 17D-v2 | Development protocol

PROVISIONAL · YouNiverse prefix coverage 16.715%. No production integration.

## Decision rule before fitting

Use the v1 creator split (seed 42), the same 450 validation creators and the
same 100 development draws. The 900 training creators supply a separate
calibration group of 180. Generate alterations independently inside each
group, including donors. No holdout labels enter the model or calibrator.

Compare the spike extension alone, then add local gap features, then the
title extension. The full model is the primary comparison. Report all three
even if the full model loses. Use the same tree settings as v1. Keep a
separate, reduced-training v1 control to isolate the effect of feature changes.

Rank by probability of any alteration, never by post ID, generator artifacts
or access to the original unaltered history. The synthetic benchmark has
20% prevalence. A positive-slope logistic calibration of the raw log odds
can change probability reliability but cannot improve the ranking. Assess
probability quality with the Brier score before and after calibration.

Use 10,000 paired seed bootstrap resamples (seed 42). Report mean ROC AUC
within 50-creator draws, counting ties as half, and the fraction of 4,000
clean presentations flagged. Since ten flags are mandatory, false positive
rate is (10 minus mean hits) divided by 40. Draws reuse creators. These
intervals condition on one creator partition. The same draws guided follow-up
work, so this is exploratory evidence.

## Stage 17C Caption check

The original pooled run had no unseen score. The nested refit withheld 135
development creators (seed 42) from fitting the vocabulary, SVD, quantiles
and interval correction. Of these, 100 contributed eligible tuning posts.
Training ended June 2 (489,601 rows). For a post on day D, recurring-title
outcomes use up to 50 posts through D minus seven days inclusive. The
June 10–23 correction used 6,788 seen rows only. MAE uses June 10–July 7.
Coverage and width use only July 1–7, in log-ratio units for width.

| Development group | Creators | Posts | MAE | July posts | July MAE | Coverage | Width |
|---|---:|---:|---:|---:|---:|---:|---:|
| Seen | 936 | 13,323 | 0.66189 | 3,197 | 0.63385 | 81.17% | 2.18761 |
| Proxy unseen | 100 | 1,361 | 0.67636 | 356 | 0.69281 | 80.06% | 2.19364 |

## Stage 17D results

| Detector | Inflation /3 | Deletion /3 | Swap /4 | Total /10 [95% CI] | AUC | Clean FPR |
|---|---:|---:|---:|---:|---:|---:|
| Historical, different pool | 0.48 | 2.34 | 2.98 | 5.80 [5.62, 5.99] | — | 10.50% |
| Original on matched draws | 0.59 | 2.20 | 3.09 | 5.88 [5.67, 6.09] | — | 10.30% |
| v1, 900 training creators | 0.63 | 2.90 | 3.97 | 7.50 [7.37, 7.64] | 0.8995 | 6.250% |
| v1 control, 720 training creators | 0.58 | 2.87 | 3.94 | 7.39 [7.27, 7.52] | 0.8984 | 6.525% |
| Control + burst | 0.67 | 2.83 | 3.94 | 7.44 [7.31, 7.58] | 0.9017 | 6.400% |
| Also local cadence | 0.67 | 2.85 | 3.96 | 7.48 [7.34, 7.63] | 0.9053 | 6.300% |
| v2, also title features | 0.69 | 2.91 | 3.97 | 7.57 [7.43, 7.71] | 0.9039 | 6.075% |

V2 gained 0.18 [0.08, 0.28] against the reduced-training control but
only 0.07 [−0.05, 0.19] against v1. The latter comparison is inconclusive.
V2 precision at ten was 75.7%. Its 243 false positives correspond to
231 missed spikes, nine deletions and three swaps. Calibration reduced
the raw v2 Brier score from 0.08581 to 0.06740 without changing top-ten
membership. These probabilities assume the synthetic class mix and cannot
be interpreted as the real-world prevalence of misconduct.

### Why the second-highest post alone is insufficient

V1 missed 237 bursts, ten deletions and three swaps. The observer below
knows the planted dates only for diagnosis. P90 here excludes the entire
planted window. V2 must instead search all candidate windows and uses the
whole visible creator history for its P90 feature.

| Planted posts | Bursts | Second post by views above outside P90 | V1 caught |
|---|---:|---:|---:|
| 2 | 84 | 28 | 9 |
| 3–5 | 89 | 50 | 13 |
| 6+ | 127 | 109 | 41 |

Even with the correct dates, 113 of 300 bursts lacked a second result
above outside P90. Conversely, v1 missed 130 of 187 that did have one.
Two posts guarantee support, not separation. A useful next diagnostic
would compare each creator's strongest natural window with the injected
window on fresh creator folds before choosing any further features.

**Decision.** Hold promotion. At current deletion and swap recall, meeting
8.50 needs 162 of 300 bursts detected, compared with 69 now.

## Reproduction

With the existing development projection and history features available,
run these in order. The last command consumes the paired v1 results.

    python -B -m eval.dev_diagnostics17
    python -B -m eval.audit_metrics17
    python -B -m eval.auditor_v2
