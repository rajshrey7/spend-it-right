# Can posting history predict delivery?

**PROVISIONAL · post-freeze research only**  
The prior final evaluation was already known when this experiment was designed.
This analysis cannot replace the competition scores. No new final test was run.

Run `python -B -m eval.weekly_delivery` with the verified development projection.
The input is upload dates from the original YouNiverse prefix (16.715% channel
coverage). No weekly subscriber or channel-view series was used. The sample
includes active development creators before applying any campaign brief.

Three LightGBM classifiers use weekly upload counts and posting gaps to predict
at least one, two or three posts in 28 days. Training uses 25,401 creator-windows
ending by 2 June 2019. The comparison preserves the planner's original four
activity bins. Brier score averages squared probability errors over the three
slots. Lower is better.

| Plan date | Creators | Original | Weekly model |
|---|---:|---:|---:|
| 10 Jun | 825 | 0.06576 | 0.05521 |
| 17 Jun | 830 | 0.07259 | 0.06018 |
| 24 Jun | 824 | 0.07208 | 0.05745 |
| 1 Jul | 821 | 0.07534 | 0.06091 |
| 8 Jul | 813 | 0.07103 | 0.05841 |

Across 4,113 creator-dates from 931 creators, error fell from 0.07136 to
0.05843 (18.1%). The paired 95% interval for the reduction is 0.00957–0.01638
using 1,000 creator resamples, seed 42. Overlapping windows share calendar shocks
that a creator bootstrap cannot capture. Delivery accuracy does not establish
an increase in campaign views. No production model or planner was changed.

Tools used were Python, NumPy, PyArrow, LightGBM, pytest and OpenAI Codex.
