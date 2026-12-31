# Stage 17F | What changed at ₹6 lakh?

PROVISIONAL · Five overlapping development windows · YouNiverse prefix 16.715%

**Keep 17E as a research candidate. Hold promotion.** June 17 explains
1,065,891 of the 1,115,128 deficit (95.6%). Removing June 17 leaves a
49,237 loss. One unusually productive slot accounts for most of the
difference, while a repeated change in the allocation policy explains
why it was displaced. No adjustment to the buyer, model, calibration,
threshold or optimizer follows from this retrospective trace.

## Two-by-two replay

Each cell is realized views. Old uses the original offline review policy,
including a one-slot cap on prioritized high-percentile anomalies. New
uses the 17E calibrated exclusion at 0.81. The four-bin and weekly columns
change delivery probabilities. All use the same eligible pool, prices,
Plan model, unshrunk forecast, 10% downside penalty and DP limits.

| 2019 | Old + bins | Old + weekly | New + bins | New + weekly (17E) | 17E − original |
|---|---:|---:|---:|---:|---:|
| Jun 10 | 1,978,987 | 2,018,833 | 1,860,123 | 1,840,784 | −138,203 |
| Jun 17 | 2,954,018 | 2,954,018 | 1,888,127 | 1,888,127 | −1,065,891 |
| Jun 24 | 2,564,746 | 4,630,972 | 2,754,895 | 3,044,565 | +479,819 |
| Jul 1 | 1,747,333 | 1,469,994 | 1,605,241 | 1,605,241 | −142,092 |
| Jul 8 | 1,651,367 | 1,651,367 | 1,402,606 | 1,402,606 | −248,761 |
| **Total** | **10,896,451** | **12,725,184** | **9,510,992** | **9,781,323** | **−1,115,128** |

Changing review first cost 1,385,459 views. Changing delivery next added
270,331. Reversing the order changes these marginal effects because DP
choices interact. Weekly delivery on the old policy looks attractive,
but its 1,828,733 gain over original becomes a 237,493 loss without
June 24. Selecting it now would chase a different single date.

C1288 was capped at one slot on all five original plans. Its old distrust
percentile was 97.77–98.77%, but its v2 probabilities were 4.64–4.76%.
These measures have different meanings. Avoidance was zero. The new
policy allowed three slots on every date. Removing the new Auditor
entirely left every clean ₹6L order unchanged. The loss did not come
from the new threshold excluding C0247. On June 17, the old slots yielded
1,268,970 against 203,079 from the two extra C1288 slots. Both delivery
settings reproduced this gap.

## Every changed slot

Numbers after # are the chronological slot within that 28-day window.
Views follow in parentheses. A dash inside parentheses means no publication,
scored as zero. Unchanged slots cancel. The replay independently rebuilt
all 1,905 creator-date label lists from development posts sorted by date
and then post ID, and verified the signed differences against total views.

| Date | Removed from original | Added by 17E |
|---|---|---|
| Jun 10 | C0882 #3 (161,102), C0906 #2 (227,916) | C1288 #2 (195,443), #3 (55,372) |
| Jun 17 | C0247 #1 (1,085,827), C0275 #1 (82,386), #2 (55,805), #3 (44,952) | C1288 #2 (55,372), #3 (147,707) |
| Jun 24 | C0882 #2 (82,787), #3 (—) | C1288 #2 (391,097), #3 (171,509) |
| Jul 1 | C0247 #2 (—), C0248 #1 (4,129), #2 (38,163), #3 (17,952), C0906 #3 (277,339) | C0882 #3 (—), C1288 #2 (171,509), #3 (23,982) |
| Jul 8 | C0962 #1 (479,257) | C0882 #3 (—), C1288 #2 (23,982), #3 (206,514) |

## Development audit

- **17A.** Only upload dates strictly before each origin enter the model.
  Training outcomes end June 2. The last tuning outcome ends August 4
  inclusive. Reproduced 25,401 train and 4,113 tuning rows, 931 tuning
  creators, Brier 0.0713591 vs 0.0584308 (weekly). The test perturbs
  current and later uploads and checks the exclusive 28-day end.
- **17C.** Post forecasts may use results through D−7 inclusive. Recurring
  title features use at most 50 mature posts. Prior text, TF-IDF and SVD
  follow the eligible training mask through June 2 for fitted statistics.
  The interval rehearsal uses June 10–23 for correction and July 1–7 for
  checking. Perturbing later counts leaves recurring features unchanged.
  The nested proxy-unseen split excludes its 135 creators from model,
  vocabulary and calibration fits. No calibration was changed. The pooled
  text matrix (554,223 × 29) matched exactly when rebuilt. The in-memory
  56-leaf refit reproduced MAE 0.663274, July coverage 81.03% and width
  2.193948. Nested proxy scores were not re-estimated.
- **17D-v2.** Verified the actual development roster partitions into
  720/180/450 distinct creators. Donors stay inside each group. The
  retrospective July history detector is not reused on earlier plans.
  The planner fits two separate models with 540 training and 135 calibration
  creators on the opposite side of each 675-creator pool, through June 2.
  Swap donors in planner stress stay on the recipient side. Seeds 0–99
  are the standalone development draws. Planner stress uses 42–46.
- **17E.** Visible outcomes require publication day + 7 strictly before
  the plan. Smearing uses earlier out-of-fold residuals. Trend activity
  ends the previous day. Trend nominates cases for resolver review and
  never multiplies expected views. The offline fixture gave zero clean
  view delta for minus Trend. No live calls or tie-breaker were used.
  The independent verifier rejected invalid synthetic plans and checked
  both grid searches, including stress and ablations. All 3,020 instances
  passed budget, four creators minimum, at most two creators at 1M+
  followers, 1–3 posts per creator and 35% maximum spend per creator.
  This count includes repeated plans. Both aggregate files matched exactly.
  Newly rebuilt development planner inputs matched the saved file byte for byte.

## What this audit cannot establish

No direct future outcome input was found under the assumed visibility
rules. The source is a multi-date crawl (October 29–November 23, 2019).
A seven-day lag on cumulative snapshot counts cannot reconstruct historical
seven-day views. The September 29 anchor is an assumption. The fixed roster
and rate card are retrospective. Model choice, threshold refinement and
delivery gating reused these overlapping tuning dates, and prior evaluation
results were known before research began. No independent generalization
claim follows. The ₹10L stress benefit turns negative without July 8 and
the ₹6L benefit disappears without June 17. Past posts suggest but do not
prove future results.

## Recheck

Use the prepared development workspace in offline mode. Run the Stage 17E
commands in planner17.md first when its local caches are absent.

    python -B -m eval.reproduce --fast
    python -B -m eval.weekly_delivery
    python -B -m eval.trace17f
    python -B -m eval.audit17f
    python -B -m eval.audit17f --refine
    python -B -m pytest -q tests app/app.py

The Makefile fast equivalent verifies the earlier 14,684 paired tuning
predictions. It does not regenerate Stage 17. The audit commands separately
rebuild the two grids and compare with saved development aggregates.
Human brief-fit review remains pending. Tools included Python, NumPy,
SciPy, LightGBM, PyArrow, pytest and OpenAI Codex.
