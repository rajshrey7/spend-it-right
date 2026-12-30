# Stage 20B | Six earlier campaigns

**Keep 17E active.** PROVISIONAL development sensitivity check. The joint forecast improved clean totals but missed the smaller agent-free total and regressed on larger-budget stress. The earlier 19D tuning comparison also favored 17E at the larger budget.

## Design

Six consecutive 28-day campaigns cover December 17, 2018 through June 2, 2019. Refit the policy components once for December 17 and hold the fits fixed. Rebuild features and eligibility at each date. The latest training view label was December 9. Each order uses prior upload metadata and results visible strictly before the plan under the seven-day lag. Move the two chronological residual folds back with the training boundary. Use the topic vocabulary available at the first origin and earlier completed growth labels. The agent-free comparison uses usual results, the historical baseline range and empirical delivery probabilities.

The projection fixes the 1,350 development creators and rate cards retrospectively. The cohort and policy settings were selected using later information. The 16.715% channel prefix and cumulative YouNiverse snapshot assumption also limit interpretation. These are earlier refits of development specifications, not independent competition scores. Past posts suggest but do not prove future results.

## Clean views by start date

| Start | Eligible | Budget | Agent-free | 17E | Joint | Joint minus 17E |
|---|---:|---:|---:|---:|---:|---:|
| 2018-12-17 | 415 | ₹6L | 5,271,234 | 3,592,081 | 5,495,103 | +1,903,022 |
| 2019-01-14 | 391 | ₹6L | 2,134,222 | 2,250,927 | 1,758,716 | -492,211 |
| 2019-02-11 | 406 | ₹6L | 7,639,196 | 8,173,814 | 7,659,642 | -514,172 |
| 2019-03-11 | 405 | ₹6L | 8,284,929 | 8,284,929 | 8,321,338 | +36,409 |
| 2019-04-08 | 388 | ₹6L | 86,355,079 | 83,627,728 | 86,225,749 | +2,598,021 |
| 2019-05-06 | 360 | ₹6L | 4,064,827 | 4,064,827 | 3,588,920 | -475,907 |
| 2018-12-17 | 415 | ₹10L | 9,106,101 | 5,610,778 | 11,659,042 | +6,048,264 |
| 2019-01-14 | 391 | ₹10L | 4,953,598 | 5,257,415 | 5,670,644 | +413,229 |
| 2019-02-11 | 406 | ₹10L | 11,021,642 | 8,794,044 | 9,731,990 | +937,946 |
| 2019-03-11 | 405 | ₹10L | 9,984,210 | 11,502,641 | 10,848,262 | -654,379 |
| 2019-04-08 | 388 | ₹10L | 84,634,728 | 83,731,993 | 87,850,277 | +4,118,284 |
| 2019-05-06 | 360 | ₹10L | 7,090,809 | 7,878,379 | 5,730,756 | -2,147,623 |

## Delivery and sensitivity

Each lost purchase earns zero. The two simulated losses are separate, without reallocation. First remove the highest realized contributor from each campaign. Then simulate each purchased creator cancelling their final booked slot, with zero extra loss if that slot had already gone unpublished.

| Budget | Policy | Views | Missing / bought | Remove biggest each date | Last slot cancelled | 20% stress | Stress gain vs same policy without Auditor |
|---|---|---:|---:|---:|---:|---:|---:|
| ₹6L | agent_free | 113,749,487 | 3 / 62 | 18,176,501 | 89,024,768 | 101,049,183 | — |
| ₹6L | 17E | 109,994,306 | 1 / 56 | 15,598,816 | 88,580,478 | 100,046,306 | +227,962 |
| ₹6L | joint | 113,049,468 | 1 / 75 | 18,006,683 | 90,824,517 | 103,780,940 | +2,704,434 |
| ₹10L | agent_free | 126,791,088 | 2 / 71 | 26,511,327 | 97,658,502 | 106,702,653 | — |
| ₹10L | 17E | 122,775,250 | 2 / 64 | 24,531,005 | 94,679,297 | 111,794,753 | +1,857,909 |
| ₹10L | joint | 131,490,971 | 1 / 83 | 30,679,597 | 97,808,215 | 110,782,997 | -1,607,842 |

Stress uses one shared draw per date (seeds 42–47). Alter 20% of the eligible pool, recompute features, then credit zero for any purchase from an altered creator. All 96 orders passed the budget and four limits. A single draw per date leaves considerable uncertainty.

## Dependence

C1016 generated 81,979,173 views in the April 8 ₹6L 17E campaign, including 80,522,734 in slot one. The three policies received the same total from this creator across the six ₹6L plans. The outlier dominates total volume but cancels in the smaller-budget comparison.

The joint forecast beat 17E on three of six smaller and four of six larger campaigns. Removing C0882 from both smaller-budget portfolios reduces the joint advantage from 3,055,162 to 132,506 views. Removing C0119 from both larger-budget portfolios takes the advantage from 8,715,721 to −1,301,205. These comparisons remove one creator across all six dates without replacement. They differ from dropping each date's individual leader.

## Reproduction

On the prepared development checkout run these commands sequentially.

    python -B -m eval.early20
    python -B -m eval.early_fit20
    python -B -m eval.replay20

Research files are under work/research20. The last command writes early_orders.json before scoring, then early_results.json with per-creator and slot diagnostics.
