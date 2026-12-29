# Stage 17D | Supervised Campaign Auditor

**PROVISIONAL · development only · 16.715% channel prefix**

The first supervised model found 750 of 1,000 planted alterations. Its
1.62-hit advantage over the existing detector came almost entirely from
deletions and title swaps. The spike improvement was inconclusive.

| Matched method | Spike /3 | Deletion /3 | Swap /4 | Total /10 | 95% interval |
|---|---:|---:|---:|---:|---:|
| Rolling jump | 0.58 | 0.40 | 1.12 | 2.10 | 1.89–2.32 |
| Existing percentile maximum | 0.59 | 2.20 | 3.09 | 5.88 | 5.67–6.09 |
| Supervised | 0.63 | 2.90 | 3.97 | 7.50 | 7.37–7.64 |
| Supervised + similar-title history | 0.67 | 2.84 | 3.97 | 7.48 | 7.32–7.64 |

Paired gain over the existing detector was 1.62 [1.40, 1.84] and over rolling
jump was 5.40 [5.13, 5.67]. By type against the existing detector, gain was
0.04 [−0.09, 0.17] on spikes, 0.70 [0.56, 0.85] on deletions and
0.88 [0.74, 1.02] on swaps.

**Decision.** Retain the first supervised model as a research candidate. The
8.50 target was missed by 1.00 hit per draw. With deletions and swaps unchanged,
spike detection would need to rise from 0.63 to 1.63 out of three. Randomly
flagging ten of fifty creators would catch 0.60 spikes on average.

After seeing the first results, we tested whether similar titles could
explain natural changes in view counts. The extra features compare posts
with neighbours at least 14 days away within the presented history. The
follow-up reused the same development draws. It gained 0.04 spikes, lost
0.06 deletions and changed the total by −0.02 [−0.13, +0.09]. Drop the extra
features. Neither model establishes a reliable improvement in spike detection.

## Protocol

Use the verified development projection through July 7, 2019. Seed 42 splits
1,350 creators into 900 for training and 450 for validation. Each group supplies
its own swap donors. The 150 release holdouts are outside both groups.
Train a four-class LightGBM with 900 clean histories, 3,600 spikes, 1,800
deletions and 1,800 swaps. Weight classes to match 40:3:3:4. Rank the 50
presented histories by one minus predicted clean probability, flagging ten.
Features include local log-view shifts, internal and boundary gaps, cadence,
title overlap and category continuity. No creator or post IDs are predictors.

All methods see the same 100 development draws (seeds 0–99) using the original
generator. The existing percentile method retains its original early reference
distribution, including earlier observations from the validation creators.
The supervised models do not use this reference. The historical 5.80 score
and the earlier 2.12 jump score came
from a different pool. Resample whole matched draws 10,000 times with seed 42.
The intervals are conditional on this split and may understate uncertainty
across creator populations. Draws can reuse creators.

Synthetic changes are easier to identify than real misconduct, particularly
when donor categories differ. The scores measure planted changes only. They
do not establish fraud or a gain in campaign views. No production weights,
thresholds, planner settings or earlier evaluation records were changed.

## Reproduction

Run `python -B -m eval.supervised_audit` from the prepared development
checkout. Local aggregate output goes to `work/research17/audit.json`.
The fit runs in memory. Tools used were Python, PyArrow, NumPy, SciPy,
LightGBM, pytest and OpenAI Codex.
