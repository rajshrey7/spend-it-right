# Offline results for 9472b46

Run from the repository root with Python 3.11 or newer.

```bash
python scripts/reproduce_results.py
```

The equivalent shortcut is `python scripts/reproduce.py --results`. Both commands use the standard library and exit before any demo setup, data ingestion, model loading or provider requests. An invalid digest or inconsistent cohort, seed or plan count fails the command.

## What can be independently calculated?

| Saved evidence | Calculation |
| --- | --- |
| Intel metrics for each cohort | Subtract caption MAE from Always-0 MAE and divide by the baseline for relative improvement. |
| Paired averages for two groups of 100 | Weight each group by its post count, check the combined MAEs and calculate both gains. |
| Prediction range statistics | Convert lower and upper miss rates to counts, derive coverage and compare mean log widths. |
| Five weekly top-ten hit counts per method | Compute each mean and the gains over both baselines. |
| Twenty Auditor draws | Sum the three intervention counts per draw, then average and compare to Jump. |
| Five dates, two budgets, eight allocations | Add the five recorded view counts in each arm. Compare full vs both baselines and stress with vs without screening. |

The source summary contains cohort MAEs, widths and percentile endpoints. It lacks individual forecasts, outcomes and resampling draws. These quantities are **saved estimates**. Independently refitting models, rebuilding post-level errors and regenerating the creator-bootstrap distributions require additional authorised inputs. The 200-post table includes the recorded provider comparison only.

## Evidence boundary

- Evaluated revision `9472b467c3c1cbf64ebf9c8a234c253c7be6d4e3`. The team had access to earlier results for this period and reports verbal permission for a rerun. Organisers determine acceptance and marks.
- Source summary SHA-256 `df084d640aea7ad103b1dc6641851ea8e3cec0d849b5809f5da9f361da826654`. The script pins the digest of the **public** projection with LF line endings, including on Windows. This checks integrity of the published input. It does not authenticate a private run.
- All values in the JSON are numbers grouped under fixed schema keys. There are no creator or post identifiers, captions, prompts, replies, addresses, per-person decisions or free text. The combined paired sample reuses the seen and unseen groups. Plan windows overlap.
- The dates in the output are plan origins in 2019. Spending totals count historical views over 28 days. Unpublished slots consume budget and receive zero. Altered creators earn zero in stress scenarios.
- Metadata source: Manoel Horta Ribeiro and Robert West, YouNiverse, Zenodo 4650046 (CC BY 4.0). We filtered and aggregated metadata. [Source and licence](../../docs/DATA_NOTE.md) and [download utility](../../src/ingest/download.py). Raw records are excluded for privacy and size. Underlying videos have separate rights.

For the detailed methods, see the [submission report](../submission/Spend_It_Right_Team_Nirvana_Report.pdf).
