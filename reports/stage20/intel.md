# Stage 20A | Can a model adapt to unfamiliar creators?

**PROVISIONAL · development only · YouNiverse prefix 16.715%.** No new independent evaluation. The original development proxy has been reviewed in prior experiments. Stage 20A is the active development Caption model. Stage 17E remains the planner.

## Design

All tuning predictions cover June 10–July 7, 2019. Training labels end June 2. Each local match is at least seven days older than the query. The target is always the log ratio against the usual ten mature posts, including for augmented examples.

Three separate panels each assign 270 creators to training, 45 to calibration and 90 to validation. No creator crosses roles or panels. None belongs to the primary 135-creator proxy group. The smaller control uses local history and retrieval with no shared title vocabulary. Each arm blends the control midpoint equally with a new L1 predictor, retaining the original bounds. Compare each approach to uniform to isolate its incremental contribution.

- **Uniform** uses character and title matches, style, historical volatility and mature context depth.
- **Short** adds one example for a third of the training rows at half weight. Each gets 3, 5, 10 or 20 visible posts. Long-context features are masked. This tests augmentation, not a separate cold-start benchmark.
- **Recency** applies exponential decay to training rows at each listed half-life.
- **Specialists** use separate models for sparse history (under 20), recurring titles (similarity at least 0.5) and unfamiliar titles. A binary model estimates how often the specialist beats a generalist using one chronological, creator-held-out training subset. It then weights the two estimates.

## Creator-disjoint selection

Mean absolute error in log-ratio units. Each panel contributes equally. Lower is better.

| Variant | A | B | C | Mean |
|---|---:|---:|---:|---:|
| Local control | 0.63711 | 0.78299 | 0.56030 | 0.66013 |
| Uniform | 0.63130 | 0.77911 | 0.55229 | 0.65423 |
| Short | 0.63773 | 0.77995 | 0.55177 | 0.65648 |
| 90 days | 0.63047 | 0.76314 | 0.55104 | 0.64821 |
| 180 days | 0.62702 | 0.77331 | 0.55086 | 0.65040 |
| 365 days | 0.62841 | 0.77461 | 0.55130 | 0.65144 |
| Specialists | 0.63304 | 0.78260 | 0.55152 | 0.65572 |

Selected **half90** before the main comparison. July 1–7 coverage was unchanged in every arm (85.71%, 83.97%, 85.77%). Two small panels exceed 85% in both control and candidate.

## Selected model against 18A

Only the winner was refit for the primary comparison. The proxy excludes all 135 withheld development creators from fitting and calibration. The seen rows intentionally test later posts by training creators and serve only as a regression check. The June 10–23 calibration uses seen rows only. July 1–7 checks have no calibration overlap. Midpoint clipping preserves the exact 18A endpoints.

| Panel | Creators / posts | Usual | 18A | Selected | Lift vs usual (95% CI) | MAE saved vs 18A (95% CI) | July coverage / width |
|---|---:|---:|---:|---:|---:|---:|---:|
| seen | 936 / 13323 | 0.78534 | 0.62696 | 0.61872 | 21.22% [18.85%, 23.47%] | 0.00825 [0.00492, 0.01260] | 80.58% / 2.062 |
| proxy | 100 / 1361 | 0.72991 | 0.63291 | 0.62578 | 14.27% [9.00%, 19.95%] | 0.00713 [0.00047, 0.01538] | 81.46% / 2.070 |

Paired intervals use 1,000 creator resamples with seed 42. On the prepared development checkout with the Stage 18A and 19B caches, run `python -B -m eval.context20` then `python -B -m eval.intel20`. Run `python -B -m eval.train20` after the Stage 18D build to regenerate the verified local midpoint model and check both development coverage rates.

**Decision.** Promote the 90-day blend for development on team lead approval. Preserve the 18A bounds and calibration. The 90-day candidate improved both point estimates with positive paired intervals versus 18A, but proxy lift was 14.27%. Reaching 20% requires MAE at most 0.58393. The remaining gap is 0.04185. This compares the complete blend with 18A. The smaller panels isolate recency weighting, with most of the incremental improvement on panel B. Intervals do not adjust for repeated research on the same proxy.
