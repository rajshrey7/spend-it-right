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
Python 3.11 Random(42).sample on 532 sorted distinct channel IDs, without replacement, rounded to 53 unseen and 479 development. The first draw gave 24, 17, 9 and 3 in ascending represented follower bands. Every populated band met the minimum of two, so retain the uniform draw. Under 10,000 has zero cohort members and cannot be stratified. Record the list and SHA-256 manifest in splits/. Keep all unseen IDs out of training, tuning and calibration. View visibility pending mentor clarification.

## 2026-12-25, approved by Shreyansh — Decision B reversed
Reopen Stage 1. Require at least 4,000 qualifying candidates before seed-42 sampling of exactly 4,000. The 479/53 split and stage2-split (e63d179) are superseded and preserved in Git. Never train on either split pending approval of v2. Retain the 8.2M committed IDs, bootstrap the first uncompressed gzip offset by streaming from the start and ignoring duplicate IDs. Check the 50% rule every 500,000 physical lines. Stop automatically at the first passing checkpoint. All reports must include observed distinct channel coverage against the channel reference, prefix bias and the unavailable original malformed/skipped counts. New counters describe the rescan only.
## 2026-12-25 — Pre-tag review and limited scoring authorization

- Leave the running writer alone. After the automatic stop check all physical channel runs, including re-entry. Outside the retained prefix inspect only the channel identifier for structure. Exclude every channel whose first and last positions straddle the boundary before computing the eligible pool. Fail closed below 4,000. Record run totals, exceptions, boundary positions and final channel coverage before tagging.
- The first 165,803 new records were rejected by the running integer-only validator. Whole-number decimal views occur in the source. Recover exact finite, nonnegative integral counts in a separate post-stop table, matching video, channel and date. Preserve staging. Never round fractional views.
- Record the source, licence, measured sizes, dates, caveats, seed and actual v2 unseen roster before tagging. The current prefix supersedes the former results only after acceptance. Any changes to an already submitted Day 3 note require mentor approval.
- Usual-result baseline and scoring authorized on tuning only. All numbers PROVISIONAL while the crawl interpretation is pending. Exclude every v2 held-out ID before historical calculation. Use a configurable lag and policy, no model fitting. The empirical interval uses training reference targets only. No calibration or test targets. No Stage 2 training until explicit approval.
- The release plan is design only. Require documented approval and submission of the exact Git commit before any human-operated test ingestion. No final-test execution by the assistant.
## 2026-12-25 | View-count reconciliation
Leave the existing writer and staging table untouched. Future writers and the combined post-stop audit share view_parser.normalize. Accept zero and finite nonnegative whole counts including decimal tokens. Invalid, negative, fractional, non-finite and missing counts remain excluded with reasons. Values outside SQLite signed integer capacity block release. Audit retained IDs once per first eligible source occurrence, while checking channel runs in the same gzip pass. Original 8,200,000 and extension IDs must reconcile against the checkpoint. Unmatched identities, differing stored values or unexplained differences block stage2-split-v2. Raw malformed/skipped counts from the original run remain unavailable. Prefix coverage is computed after the stop.
PROVISIONAL v1 baseline only. Approved to use frozen stage2-split development exports during audit. The 53 unseen IDs remain excluded. Scores are isolated from v2. Prefix coverage 11.77%, legacy skip counts unknown, file-order bias and snapshot assumptions apply.
## 2026-12-25 | Team lead approved split v2
Accept stage2-split-v2 at f2ebe30, seed 42, 1,350 development and 150 unseen. Proceed to Stage 3 baselines and scoring only. Snapshot policy remains provisional. Exclude unseen creators and all test dates. Score June 10 through July 7 for usual results. For the five mandated planning and topic dates only, use their 28-day development outcomes through August 4 for evaluation. No calibration fitting.

## 2026-12-25 | Stage 3 history audit and pending planner rule

The 30-post cap applies to brief fit and activity. Apply the provisional seven-day visibility rule across all earlier retained posts before taking the latest ten for the usual result. An upload burst previously hid valid older observations. The audit found 40 incorrect short histories across 15 creators, including 16 false zeroes. The shortest corrected case had 444 visible results. The minimum development history is 12 complete calendar months by August 4. Earlier qualification alone does not guarantee ten outcomes on any given plan date.

Proposed by the team lead, pending approval and disabled. For planning only, with one to nine visible posts use the median of the creator's own visible posts. With zero genuine visible posts use the same price band's development creators only, with earlier visible outcomes only. In the zero case confirm the aggregation convention before activation. Preserve the ten-post requirement for all official post scoring. Both proposed paths would affect zero of the 71 and 59 post purchases across five dates in the corrected provisional usual-result plans. Wait for review.

## 2026-12-25 | Team lead accepted the history fix and rejected the fallback

The proposed planner exceptions for one to nine and zero visible outcomes are rejected as unnecessary. Keep the 30-post window for activity and brief fit only. Require the ten latest visible earlier outcomes for the usual result, including in official post scoring. No fallback is enabled.

Mentor clarification about the October 29 through November 23, 2019 collection window remains pending. All view-based outputs stay PROVISIONAL. If the mentor rejects one-date treatment, replace the source with timestamped view snapshots or a genuine single collection date. Obtain approval before changing the dataset, split or date anchor. Later follower snapshots are limited to the price band and most-followed ordering.

## 2026-12-25 | Stage 4 approved by team lead
Build the baseline planner with independent allocation checks, editable budgets and creator exclusions, and a plain local UI. Test four-creator failures and alternative budgets. Mark all numeric outputs PROVISIONAL with the 2019 plan date and pending collection-window decision. No generative calls in the prototype. Do not train models or proceed to Stage 5. Retain the ten-result rule and approved v2 holdout.

## 2026-12-25, approved by Shreyansh | Stage 4 closed
Accept the local spending planner, UI, allocation tests and replay at b976fa2. The next deliverable is a Stage 5 plan for team-lead review. Training, LLM inference and final-test access remain paused. The approved v2 split, seed, log target, MAE and challenge limits remain fixed. The mentor decision on the October 29 to November 23, 2019 collection window is pending. All view-based results are PROVISIONAL.

## 2026-12-25, approved by Shreyansh | Stage 5 amendments
Stage 4 closed. Stage 5 development-only training authorized. The Stage 5 settings agreed before scoring were seed 42, LightGBM quantile alpha 0.1, 0.5, 0.9 separately for caption (official scored mode) and plan (history only). Compare exactly 15 and 31 leaves with 100 rounds, learning rate 0.05, minimum 100 rows per leaf, max_bin 63, no row/column subsampling, deterministic CPU, no early stopping. Choose lower model-choice MAE then lower mean pinball loss then fewer leaves. Training publication cap June 9, maturity through June 3 for June 10 predictions. Model choice June 10 to July 7. Calibration July 8 through July 28 inclusive for both tails, S and every fitted correction. July 29 to August 4 excluded from correction and fitting. All dates in 2019. No official unseen creator in any development computation, no final outcomes, no prompted baseline.

A2: compare symmetric and separate 10% tails on a fixed short rehearsal only. June 10–13 temporary choice, June 20–24 temporary calibration, July 1–7 evaluation only. Flag a tail imbalance above 3 percentage points using earlier selection evidence. Report both variants regardless. Compare weeks and historical dispersion terciles. No in-sample interval reporting. Keep rehearsal diagnostic only. No changes based on rehearsal. Creator bootstrap 1,000 draws. Timebox one evaluation pass. 
A3: compare positive risk weights 0.10, 0.25, 0.50, 0.75 on both budgets and all five development dates. At the 99% multiplier cap choose the highest summed views normalized by the matched most-followed budget total, breaking ties by higher risk weight. Report optimistic retrospective selection separately. All actual historical plans use the previously fixed 0.25 comparison and training-only model settings or a value observable strictly before the planning date. Do not backdate selection.
A4: use expanding forward out-of-fold residuals only. Cap exp(residual) at 95%, 99% and 99.9%, with 99% the initial value. Report coverage of the data prefix in every downstream report. All view outputs PROVISIONAL with the multi-date caveat. Stop before Stage 6.

## Approved run specification
The immutable v2 config and visibility hashes are unchanged. The grid extension lives in config/stage5.json. The 2026-12-25 A1 decision supersedes earlier July 8 to August 4 correction entries. July 8–28 only, including interval and residual corrections. Proxy scores use five development-creator exclusion folds and the first precommitted candidate. Zero baseline official width uses all pre-choice training labels for reference only. Any fitted input to historical forecasts obeys the stricter earlier-availability boundary. Assess lambda and the residual cap at both budgets. Use all five dates for sensitivity and show the subset with complete outcomes by July 28 separately. Rank by sum of views divided by most-followed totals within each budget, then add the two ratios. Tie-break by larger positive penalty. No tuning result is retroactive.
 
Validation before reporting found a within-day ordering mismatch against the frozen Stage 2 scorer. Rebuild all post targets and features in chronological date and ascending ID order. Keep plan-date eligibility ordering consistent with Stage 4. Invalidate the exploratory run entirely, retain the grid and seed unchanged, and require independent recomputation of every historical testable target and the reference interval before the verified fit.

Stage 5 review evidence (PROVISIONAL). Prefix coverage 16.7150%. For the shared June 10 fit, strict pre-plan availability excludes observations first visible on June 10. June 2 is the final training publication date. June 3 is available to a same-day post scorer only. The independent target comparison matched 554,223 of 554,223 rows. Production calibration used 10,938 July 8–28 targets. Tail imbalance selected separate lower and upper corrections for the ten-post modes. The optimistic risk selection was 0.10 at the initial 99% cap, using the four tuning campaigns whose final publication fell by July 28. The fifth campaign is replay-only for this choice. Development rehearsal MAE evidence is inconclusive and the selected planner falls below the Stage 3 usual-result benchmark at both budgets. Await team review.

## 2026-12-25, approved by Shreyansh | Stage 5 closed and Stage 6 authorized
Accept c2b7cd4 and retain the 99th-percentile residual cap. PROVISIONAL, channel prefix coverage 16.7150%. At INR 1,000,000, usual to learned lost 2,850,980 realized views, mainly June 10 and July 8. Raising the cap added 8,125,746, including 7,332,480 from C1198 on July 1. Twelve distinct creators contributed to each swing. The forward rehearsal did not establish a clear MAE gain. Use plan-mode features and publication probability for spending. Final adjustments end July 28.

Retain Stage 5 as intel_no_trend. Add a dated topic forecast to intel_full as one feature only. Compare weekly Ridge (standardized, alpha 1) and deterministic 31-leaf LightGBM (100 rounds, seed 42); select by earlier completed development origins for Intel, and report both on five tuning dates. Auditor uses max clean-reference percentile across spike, boundary/internal gaps, and title-text cosine shift. Development seeds 0-99 only. Two independent human labels per title; defer brief-fit changes pending annotations. Stop before Stage 7.

## 2026-12-25 | Stage 6 review, approved by Shreyansh
Lock the saved LightGBM Trend Scout, selected on development tuning (4.6 hits/10 versus Ridge 3.6, last-month 1.0, seeded random 1.8). Ridge supplied the historical feature ablation under the earlier-availability rule. Retain frozen Stage 5 intel_no_trend at c2b7cd4 with the 99th-percentile residual cap. Paired caption MAE gain was +0.00020 [-0.00037, +0.00085] and plan gain was -0.00064 [-0.00170, +0.00026]. Neither established an improvement. The Auditor remains on hold at 4.48/10 pending the spike and deletion revision. Title shift stays frozen. All results PROVISIONAL, source prefix coverage 16.7150%.

Auditor revision, pending review. PROVISIONAL, 16.7150% prefix coverage. Inspecting the first ten missed cases of each type showed six spike maxima unchanged to four decimals after injection. A 456-day hole with a 112.4-day 90th-percentile cadence ranked 28th. The first local boxcar and span-gap revision scored 5.48/10. Adding fivefold magnitude agreement and comparison against a separate peak raised the development score to 5.80/10 [5.60, 6.00]. Spike 0.61/3, deletion 2.33/3 and swap 2.86/4. The title-content score is frozen; all detectors compete for ten flags. This misses the 6.0 point-estimate target. Seeds 0-99 informed the revision as well as evaluation. No Stage 7 approval.

## 2026-12-26 | Stage 6 approved by Shreyansh
Approve Stage 6 at 1f9c25c. PROVISIONAL, 16.7150% prefix coverage. LightGBM Trend Scout 4.6/10. Frozen Stage 5 intel_no_trend remains primary, residual cap 99%. Campaign Auditor 5.80/10 versus jump 2.22/10 on development seeds 0–99. Accept the result below the 6.0 target. Keep seeds 1000–1019 and the 150 unseen creators sealed.

C0890 had two boosted log1p views (7.30, 8.90), both below the immediate surrounding posts (7.86 and 9.25). Clean C0942 had seven elevated posts with a minimum of 8.56 above both preceding posts (5.95, 5.48). Multiplication preserves underlying variability. Sharp sustained lifts can occur naturally and planted bursts can lack visible edges. Stage 7 planning only pending approval.

## 2026-12-26 | Stage 7 approved by Shreyansh
Mentor Q&A is unavailable this round. Adopt 2019-09-29 as the assumed observation anchor with seven-day visibility. The 29 Oct to 23 Nov 2019 crawl gives cumulative counts with unequal exposure. Prefix coverage 16.715%. Check monthly drift with reports/stage5/monthly.csv. Keep PROVISIONAL throughout. Keep base.yaml fixed. Use top ten by first-slot risk-adjusted value per rupee or Scout, and at least one of distrust >=90%, fit 40–45%, or avoidance 7–10%. Use maximum clean-reference percentile, frozen plan-mode Intel and no direct growth multiplier. Stage 8 requires review.

## 2026-12-26 | Stage 7 approved by Shreyansh
Approve the Stage 7 implementation at 6e22803 following the team lead's local UI and live Gemini check. The committed timing and cost evidence covers cache and offline runs. Stage 8 planning only pending approval. Preserve the development boundary, held-out roster, final Auditor seeds and human-operated release gate.

## 2026-12-26 | Stage 8 development decisions
Approved by Shreyansh. Preserve model and split identities. Fit-free replay only. Trend ranks separately. Use paired development draws and dated mature residuals. Keep the resolver policy identical in each ablation so omitted fields cannot induce extra fallback behavior. The portfolio interval is exploratory, covering three of ten tuning campaigns. The brief CSV remains unlabelled. The release plan required an annotated tag and independent human authorization. No tag, submission, final run or live smoke during this milestone.

Stage 8 review only. The original proposal required code review, an annotated release tag and external approval. Stage 8.1 superseded the signature requirement. The 200-post paired script uses provider ID and rates in the independent config, seed 42, equal strata and no replacement, no substitution and an exclusive durable claim. Final data sharing requires review of every caption and evidence of organizer permission. No calls, no submission or tag authorized in this milestone. Split, parameters and model bytes remain frozen.

## Stage 8.1 | Repair authorization from Shreyansh after review of 0b30c25

The native Windows gate replaces external signature and Linux mount requirements. Keep the annotated tag, clean checkout, model and split hashes, documented submission and explicit consent. Claim the local one-use journal only after projection, model, plan and sample checks. Never rerun a consumed attempt. This change grants no tagging or evaluation permission.

Keep the approved splits, seed, objective, risk penalty, 99th-percentile residual cap, weights and three detectors unchanged. The corrected rolling jump uses each post's last ten visible results. PROVISIONAL development mean is 2.12 against 5.80 on draws 0 through 99. The previous whole-history baseline of 2.22 is retained as history. The ten replay summaries matched. Publication-weighted upper scenarios are informational. The portfolio simulation covered 3/10 tuning plans, with 92/115 purchase observations below their median. Prefix coverage remains 16.715% and windows overlap.

The production comparison uses the chosen frozen caption and plan grids, July 8 through 28 corrections, the locked LightGBM topic forecast and the same deterministic matched review rule as tuning. The 100 plus 100 paired selection uses one Random(42) stream, ten history values and operator-reviewed titles. Synthetic execution uses substitute seeds, fake providers and fictional dates only. Hold for review before any tag or real evaluation.

## Stage 8.2 | Pre-release checks, 2026-12-26

Shreyansh supplied the verified live Gemini smoke result below. It supersedes the earlier failed parsing check for this example. No new provider request was made for this prep pass.

```json
{"model": "gemini-3.1-flash-lite", "http_status": 200, "input_tokens": 152, "output_tokens": 73, "thoughts": null, "cost_usd": "0.00014750", "validated": true, "ms": 1106.68}
```

Keep the frozen allocation and grounding logic. The private UI package contains the verified development pools and portfolio scenarios only, plus code, configuration and the reviewed cache. Default to replay when live use is disabled or the credential is absent. Display the PROVISIONAL assumptions, per-plan charge and exploratory coverage alongside decisions.

The release receipt helper requires human approval. The separate post-approval preflight stops before the one-time claim and provider requests. Neither change authorizes a tag or evaluation.

## 2026-12-27 | Stage 9 promotion, approved by Shreyansh

Promote **9A only** on main from adac5e0. Preserve the Stage 5 reference under work/stage5/verified and reports/stage5. Keep the earlier plan inputs in the private work/archived-adac5e0 archive. PROVISIONAL throughout, with 16.715% prefix coverage and the existing snapshot and seven-day visibility assumptions.

* Fit six 28-leaf LightGBM regressors at quantiles 0.1, 0.5 and 0.9 with seed 42. Both modes add richer visible history. Only Caption uses the training-only TF-IDF vocabulary, 24 SVD components and cosine similarity to earlier titles. All 535,809 training labels end by June 2, 2019. The Plan multiplier uses 66,604 chronological out-of-fold residuals and the existing 99th percentile cap.
* Fit separate non-shrinking conformal adjustments on 10,938 July 8-28 rows. Neither full-history model needed extra widening. The separate three-post adjustment adds 0.191674 per side. Evaluate interval quality on July 1-7 with June 20-24 rehearsal corrections. The final calibration rows never score their own corrections.
* Caption tuning MAE fell from 0.76469 to 0.74937. Plan fell from 0.76671 to 0.76270, with a paired creator-bootstrap gain interval spanning zero. The forward rehearsal covered 81.03% and 81.06% with widths 2.5157 and 2.5404, respectively. See reports/stage9/intel.json.
* The five overlapping dates across both budgets produced 40,836,932 replay views, up 6,976,932. Both budget-specific paired intervals include zero. July 8 drives the larger-budget gain. The exploratory 2,000-draw portfolio range covered 5/10 plans versus 3/10 previously. Of 104 published purchases, 69 fell below the conditional median. Keep all portfolio warnings.
* **Reject 9B.** The rank variant scored 5.52/10 and logistic scoring 4.33/10. Retain the approved Auditor at 5.80/10 versus corrected jump 2.12/10.
* **Reject 9C.** The bin-boundary experiment alone gave 33,642,361 views versus 33,860,000 previously. Combining the bin change and shrinkage gave 34,659,769, a gain of 799,769 with paired 95% interval [-278,412, 1,877,950] and unchanged 3/10 portfolio coverage. Keep the original publication bins, risk penalty 0.10 and allocation objective. Only the Plan inputs and their derived estimates change.

No release tag or final evaluation is authorized by this promotion.

## Stage 10 experiment | 2026-12-27

Shreyansh requested development-only sensitivity, evidence-led review, scenarios and risk reporting on exp/stage10-ux-agents from cb0cdbb. Use the existing Stage 9A weights and the Stage 6 auditor (5.80 vs corrected jump 2.12). The original lag is seven days. Stress 14 and 21 days at inference with identical dates, training and forecast models. At 14 days and INR 600,000 the full plan lost 422,869 views to the usual-result planner. See reports/stage10/summary.md for every omission. Coverage remains exploratory at five of ten tuning portfolios.

For comparable historical decisions use MatchedReview in each full arm. The interactive semantic resolver uses first-slot publication-weighted scenarios, rank among all eligible creators, current distrust and its strongest reference signal, and relevance/avoidance. Counterfactuals relax one ruling holding all other actions fixed. Before and after compare complete allocations, so redistribution can move a kept creator. Risk preference is a user scenario only. The default 10% penalty remains the official comparison. The UI offers 25% and the parser accepts 50% for stress. Recompute the same objective and break-even sensitivities under the selected penalty. All plans still require human approval.

Stage 10 merged into main. Commit `128559b` includes five reviewed development Gemini rulings for offline replay. Original recordings remain private. The synthetic provider tests are separate.

## Stage 11 review and pre-release isolation

Stage 11A was dropped. Its uncertainty and publish-probability experiments remain archived on `exp/stage11a-uncertainty` at `1f60234`. Stage 11B merged into main at `b98e424` with the campaign workspace, creator drawer, ruling overrides and executive export.

Stage 11.2 confines historical mixed-cohort readers to isolated archival workspaces or scoped synthetic fixtures. Normal development uses the verified projection. The release runner retains its own authorization checks. The independent development audit covers 75 distinct frozen artifacts across three profiles. The release gate checks its 45-artifact subset twice and verifies the private projection separately.

At the Stage 11.2 review the annotated tag targeted `cb0cdbb`. That target is historical. The completed evaluation is recorded under Stage 18D.

## Stage 12 | 2026-12-27 | `e6c0541`

Enable `gemini-3.1-flash-lite` for uncached briefs, conversational questions and compound edits when live mode and credentials are present. Ground answers in the current plan's facts and retain the digit-blocked validator. Keep the five reviewed Gemini rulings available for offline replay. Cache immutable development evidence and exact scenario results in memory. Keep previews and approvals separate for each plan version.

Share a default USD 0.01 allowance across a brief, its edits, restores and questions. Apply a USD 0.10 ceiling across the process. Reserve before sending a request and retain the reservation when a timeout leaves cost unknown. Use cached or deterministic responses when credentials, time or budget are unavailable. Process restarts reset these counters.

## Stage 12.1 | 2026-12-27 | `2920d90`

Allow up to 6.5 seconds for live brief interpretation and 4.5 seconds for edits and questions. Internal conflict rulings share the remaining time with the solver. Prepare the default safety filter at startup and reuse a validated campaign ruling only for identical evidence. All 8,226 development filter comparisons matched the original logic.

Request broad gaming or technology terms alongside product keywords. When eligible creators fall below the minimum, show any category expansion and its effect on Check before confirmation. In the June 17 development example, “gaming headset” alone qualified 1 creator. Adding the existing gaming vocabulary increased that to 386 before agent review. Safety, spending and exclusion rules stayed fixed.

The password-protected Render deployment `dbed983` used the reviewer bundle from `2920d90`. Both Nova Drift briefs qualified 338 creators. Gemini handled the briefs, C0275 questions and compound edits live. Full plan times were 10.20 seconds on the first request and 6.00 seconds warm. Questions took 1.90 and 1.60 seconds. Edits including the solve took 4.02 and 3.24 seconds. The first plan missed the 10-second target. Some internal rulings used replay or fallback after timeouts or deadline exhaustion. These are development observations, not final scores.

At the Stage 12.1 review, the development suite passed 116/116 tests and all 75 distinct artifact hashes matched. The release reference at that review was `f548a5b`. Any replacement or evaluation requires separate authorization and matching submission evidence.

## Stage 18D · selected development stack

Shreyansh selected 18A Caption for post scoring, 9A history-only Plan, 17A weekly publication probabilities, 17D-v2 calibrated screening at 0.81 and the 17E planner with 10% downside. Offline replay matched all ten tuning orders. The 18B Caption candidate missed proxy parity. The 18B Plan and 18C repeat penalty hurt the larger budget and stress protection. Their research reports and synthetic regression checks remain.

The earlier one-time evaluation [documented in the original report](https://github.com/rajshrey7/spend-it-right/blob/3b9b83d1e1f4e18940de87c1de8e1d0d97ce5d0a/reports/final/final_results_summary.md) was completed before this work. These development comparisons cannot replace it. No second release tag was created. No new evaluation was run or authorized here. A separate journal_v2 destination does not reset the earlier attempt. Any repeat evaluation requires resolution of the challenge rules and fresh independent evaluation conditions. V2 records replies individually, spaces attempts by at least five seconds and permits three bounded retries on 429, 503 or timeout. Ambiguous timeouts may incur additional provider usage.

## Stage 20D development Caption decision

Shreyansh approved Transfer + scale if the July proxy MAE increase was below 0.005. On 356 July development posts it increased by 0.004677364518949068. Activate Transfer + scale L1 with normalized CQR on the development branch. The proxy improvement over the entire tuning period has a paired interval spanning zero. The original proxy lift and width targets remain unmet. See [the development comparison](../reports/stage20/intel_v2.md) for the dated inputs, assumptions and replication commands.
