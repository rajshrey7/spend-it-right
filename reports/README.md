# Reports and evaluation evidence

## Final submission

[Six-page report](final/Spend_It_Right_Final_Report.pdf) · [Slides](final/Spend_It_Right_Presentation.pdf) · [PowerPoint](final/Spend_It_Right_Presentation.pptx) · [Access guide](final/LINKS_AND_ACCESS.txt)

Start with the [final scorecard](final/final_results_summary.md) for the five campaign dates, paired intervals, baselines and limitations. The [200 sanitized Gemini responses](final/gemini_200_responses.jsonl) document the separate recovery after the initial timeout. Organizer acceptance of that recovery is unconfirmed.

The [team pitch and judge Q&A](final/TEAM_PITCH_AND_QA.md) includes the speaking order and two-minute demo storyboard.

## Development evidence

The numbered folders preserve the paths used by the reproducibility checks. Their results describe development experiments. Use the final scorecard above for submission figures.

| Question | Evidence |
|:--|:--|
| How sensitive was the plan to the visibility delay? | [Visibility analysis](stage10/summary.md) · [₹6 lakh diagnostic](stage10/six_lakh_diagnostic.md) |
| How did the promoted models compare? | [Intel metrics](stage9/intel.json) · [Campaign comparison](stage9/campaign.json) |
| What does the public reproduction command rebuild? | [Tuning tables](stage8/summary.md) · [Bootstrap intervals](stage8/bootstrap.json) · [Replay plot](stage8/replay.png) |
| How did the early agent review work? | [Resolver ledger](stage7/ledger.json) · [Latency](stage7/latency.json) |
| How were the original agents evaluated? | [Trend Scout and Auditor review](stage6/review.md) · [Intel report](stage5/report.md) |
| What were the starting benchmarks? | [Planner replay](stage4/README.md) · [Baselines](stage3/report.md) |

[Reproduction instructions](../README.md#quickstart) · [Data assumptions](../docs/DATA_NOTE.md) · [Archived release procedure](../docs/DAY12.md)
