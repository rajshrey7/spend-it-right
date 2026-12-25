Keep existing split pending mentor review. Use seed 42 and pre-cutoff video categories only.
Expected views = max(0, (usual+1) * exp(q50) * mean(exp(capped residual)) - 1). Cap magnitude pending. Tuning plans use uncalibrated quantiles. Calibration outcomes must predate the plan. Final model calibration spans July 8 through August 4, 2019 inclusive.

## Stage 1 category share — 2026-12-25, approved by Shreyansh

Count each distinct video ID once for its valid channel if the publication date is valid and before 2019-08-05. Include videos before 2016-10-01 in this denominator. Include videos with unusable titles or views and count missing categories as off-topic. The numerator counts exact Gaming or Science & Technology matches. Require at least 50% before seed-42 sampling. For the 40-post minimum use only study-window posts with a usable title and nonnegative integer views. The active run used the earlier validator, so verify its selected cohort independently.

## 2026-12-25, approved by Shreyansh
Stage 1 ingestion intentionally truncated. Data is a prefix of the source file after filtering. Retain the last committed batch, with no automatic recovery or gzip replay. The writer had already exited at the 8.2 million progress marker before the requested approximately 10 million stop. Any extension requires review.

## Decision B — 2026-12-25, approved by Shreyansh

Date correction: the earlier message said 2025. The approval date is 2026-12-25.
The 4,000 candidate-pool target was a sampling goal, not a challenge requirement. Accept all 2,810 candidates, 1,190 below target, from the intentionally truncated prefix of 8,200,000 committed rows covering 11.77% of reference channels. This yields 532 qualifying creators against the official minimum of 300. Ingestion stays stopped.

Known limitations to include in every downstream report:
- File-order prefix bias can change creator coverage and category shares. Results apply to this retained cohort.
- Malformed and skipped counts are unavailable, limiting exclusion reconciliation and sampling-bias estimates.
- The cohort of 532 falls below the 1,500 cap. A 10% unseen split gives about 53 creators. Report creator-level confidence intervals for held-out metrics.

Stage 1 CLOSED under decision B. Stage 2 begins with plan review.

## Stage 2 creator split
Python 3.11 Random(42).sample on 532 sorted distinct channel IDs, without replacement, rounded to 53 unseen and 479 development. The first draw gave 24, 17, 9 and 3 in ascending represented follower bands. Every populated band met the minimum of two, so retain the uniform draw. Under 10,000 has zero cohort members and cannot be stratified. Freeze the list and SHA-256 manifest in splits/. Keep all unseen IDs out of training, tuning and calibration. View visibility pending mentor clarification.

## 2026-12-25, approved by Shreyansh — Decision B reversed
Reopen Stage 1. Require at least 4,000 qualifying candidates before seed-42 sampling of exactly 4,000. The 479/53 split and stage2-split (e63d179) are superseded and preserved in Git. Never train on either split pending approval of v2. Retain the 8.2M committed IDs, bootstrap the first uncompressed gzip offset by streaming from the start and ignoring duplicate IDs. Check the 50% rule every 500,000 physical lines. Stop automatically at the first passing checkpoint. All reports must include observed distinct channel coverage against the channel reference, prefix bias and the unavailable original malformed/skipped counts. New counters describe the rescan only.
