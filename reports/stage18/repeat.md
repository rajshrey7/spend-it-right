# Stage 18C | Does a repeat-purchase penalty recover the smaller budget?

**PROVISIONAL · development only · reject the change.** The candidate gained 2,050,285 views over Stage 17E at ₹6L and lost 1,282,482 at ₹10L. It cleared the original ₹6L total by 935,157, but failed the larger-budget and stress safeguards. Keep Stage 17E. No budget-specific switch.

## Single policy tested

For the kth slot, score the publication probability times expected views less k × 10% of the expected-to-lower gap. This leaves the first purchase unchanged and charges an additional downside penalty for each previous purchase from the same creator. It is a diversification heuristic, not a fitted correlation estimate.

Use the same exact DP, eligibility, prices, 17A probabilities, 17D-v2 exclusion at .81, Plan predictions, review priorities and stress draws as 17E. Lock all orders before reading tuning labels. Every date matched the saved 17E clean and stress controls, including the stress control without Auditor. All 60 orders passed the independent budget and four-limit checks. No threshold or creator-specific search.

## Clean views

| 2019 | ₹6L 17E | ₹6L 18C | Change | ₹10L 17E | ₹10L 18C | Change |
|---|---:|---:|---:|---:|---:|---:|
| Jun 10 | 1,840,784 | 1,852,650 | +11,866 | 3,494,391 | 3,481,095 | −13,296 |
| Jun 17 | 1,888,127 | 1,924,669 | +36,542 | 4,663,268 | 3,335,277 | −1,327,991 |
| Jun 24 | 3,044,565 | 4,897,950 | +1,853,385 | 4,193,596 | 4,193,596 | 0 |
| Jul 1 | 1,605,241 | 1,665,485 | +60,244 | 10,160,800 | 10,219,605 | +58,805 |
| Jul 8 | 1,402,606 | 1,490,854 | +88,248 | 9,859,466 | 9,859,466 | 0 |
| Total | 9,781,323 | 11,831,608 | +2,050,285 | 32,371,521 | 31,089,039 | −1,282,482 |

- ₹6L on June 24 supplied 90.4% of the gain. C0230 slot one earned 2,349,961, replacing C0275 slots one through three, C0906 slot one and C1288 slot three (496,576 combined). Omitting that date leaves +196,900. On June 17 the new policy recovers just 36,542 of the original 1,065,891 gap.
- ₹10L on June 17 replaced eleven slots worth 1,824,547, including C0247 slot one worth 1,085,827, with C0403 slot one worth 496,556. Omitting this date leaves +45,509. The other four omissions all leave a deficit.

## Stress with 20% altered creators

| Policy | With Auditor | Without Auditor | Difference |
|---|---:|---:|---:|
| ₹6L 17E | 9,055,170 | 8,908,569 | +146,601 |
| ₹6L 18C | 10,766,902 | 8,831,765 | +1,935,137 |
| ₹10L 17E | 30,014,335 | 24,478,694 | +5,535,641 |
| ₹10L 18C | 29,848,916 | 28,860,113 | +988,803 |

The ₹10L stress result with Auditor fell 165,419. Most of the decrease in the measured Auditor advantage comes from a stronger without-Auditor control (+4,381,419). The detector itself did not change. At ₹6L, omitting June 24 reverses the stressed gain against 17E to −342,601.

Historical experiment only. At commit `c03280f`, run `python -B -m eval.repeat18c` with the local Stage 17E development caches. The script prints every changed ordinal, unpublished slots, and leave-one-date-out deltas. Python, NumPy, pytest and OpenAI Codex were used. The 28-day windows overlap. The YouNiverse 16.715% prefix, seven-day visibility assumption and repeated development comparisons limit generalization. Past posts suggest but do not prove future results.
