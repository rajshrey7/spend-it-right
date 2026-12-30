# Stage 19D | What changes when we forecast purchased slots directly?

**Keep 17E. PROVISIONAL, development only.** Five overlapping 28-day campaigns at each budget, 16.715% channel prefix, seven-day visibility assumption. The earlier evaluation was already known. No independent competition score is implied.

## Evidence

| Forecast | Clean ₹6L | Clean ₹10L | Stress ₹6L | Stress ₹10L | Auditor gain ₹6L | Auditor gain ₹10L |
|---|---:|---:|---:|---:|---:|---:|
| 17E | 9,781,323 | 32,371,521 | 9,055,170 | 30,014,335 | 146,601 | 5,535,641 |
| Pooled | 15,897,535 | 24,356,884 | 12,366,600 | 24,963,736 | 326,713 | 1,545,104 |
| Slot-specific | 15,897,535 | 24,356,884 | 12,366,600 | 24,963,736 | 326,713 | 1,545,104 |
| Joint | 16,146,977 | 24,575,478 | 12,382,428 | 25,909,911 | 146,601 | 860,939 |
| Disagreement penalty | 15,312,297 | 28,915,876 | 12,721,499 | 25,789,929 | 211,921 | 1,133,502 |

All 150 research plans and 30 controls passed budget and campaign limits. The controls reproduced earlier totals. Agent-free earned 9,535,358 and 20,656,654. Most-followed earned 2,096,074 and 18,395,013. Each stress comparison uses the same planted 20% set for the same date with altered purchases valued at zero. Auditor gain compares against that forecast's own no-Auditor stress arm.

## Joint return minus 17E, realized views

| Date | ₹6L | ₹10L |
|---|---:|---:|
| June 10 | +1,604,949 | +1,411,795 |
| June 17 | +1,605,081 | +614,440 |
| June 24 | −300,780 | +291,932 |
| July 1 | +671,547 | −6,598,800 |
| July 8 | +2,784,857 | −3,515,410 |
| Total | +6,365,654 | −7,796,043 |

At ₹10L, the joint plan dropped C1198 slot 1 (7,332,480 views in each July replay) and C0403 slot 1 (1,616,122 and 1,577,686). Other purchases partly offset those losses. At ₹6L, the joint model added C1016 slots 1 and 2 (649,038 and 1,254,444) in both early June windows and C0417 slot 3 (1,898,013) on July 8. Overlapping windows can repeatedly credit the same outcome. These totals measure repeated decisions, not unique audience reach. Do not use creator identities to change future selection.

Dropping one date at a time, joint's minimum lead over agent-free was 3,826,762 at ₹6L and 1,760,343 at ₹10L. For 17E those figures were −277,736 and 5,384,735. No candidate preserved both clean totals and stress gains. Choosing each budget's winner after seeing outcomes would bias the comparison.

## Method and limitations

Use development histories only. Earlier upload counts enter immediately. Views require seven full preceding days. Train on 28-day steps, ending with a May 6 forecast whose labels end June 2. Each training fold caps published return ratios at its own 99th percentile. Training features exclude IDs, titles, followers and price. Four earlier rehearsals compared conditional log errors against usual, not full earlier budget replays. Pooled and slot forecasts had higher errors on all four (1.12–1.22 versus 0.80–0.88). A conditional arithmetic mean is not optimized for absolute log error.

The pooled Tweedie model estimates a common published return. The slot version adds purchase position. Both use 17A publication probabilities. Joint trains with zero for nonpublication and subtracts publication probability once to reverse the +1 views offset. The disagreement arm averages the minimum and median cumulative values across 17E, slot and joint. This is a disagreement heuristic, not a portfolio risk guarantee. Retain 17E lower estimates capped by each expected value, 10% downside penalty, 0.81 audit threshold, offline safety policy and exact DP. Check all orders before opening tuning outcomes.

Run on the prepared development checkout with 17E inputs installed.

    python -B -m eval.slots19
    python -B -m eval.planner19

Local outputs live under work/research19. No serving changes.
