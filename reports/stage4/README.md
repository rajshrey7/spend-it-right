# Stage 4 | Spending plan review

**PROVISIONAL — all figures for the five 2019 dates.** Mentor clarification is pending on whether the October 29 to November 23, 2019 collection window qualifies as a single date. If rejected, historical views require timestamped snapshots or a genuine single-date source. The prefix covers 16.715% of reference channels. File order and crawl age may bias the results. Legacy skip counts are unavailable.

## Run locally

Open PowerShell in the repository root on the prepared Windows machine with the approved v2 Parquet files. If the server already shows Ready, use the local URL directly. Otherwise run the following command.

    py -3.11 -m stage4.app

Wait for Ready, then open http://127.0.0.1:8765 in a browser. The first load verifies the v2 manifest and prepares historical features. Keep the console open while using the UI. Ctrl+C stops the local server. For another machine, install Python 3.11, pyarrow 18.1.0 and psutil 6.1.1 and restore the exact v2 development exports locally. GitHub excludes the dataset.

Choose June 10, 2019 and the gaming brief. Compare the two budget buttons. Exclude a selected creator and verify both allocations update. Check a rejected creator by requiring inclusion. Try sunscreen, then gaming with a budget of 1000 rupees. The former has too few eligible creators. The latter cannot pay for four creators. Return to gaming and a valid budget to save a local JSON record. Approval is local only. No payment or external service is connected.

## What the numbers mean

The expected-result column is a planning proxy. It multiplies the median of the latest ten outcomes visible under the provisional seven-day rule by the expected number of publications. Each purchase slot uses the fraction of four earlier 28-day windows with at least that many uploads. The objective subtracts a quarter of the gap between the median and lower estimate before applying publication probabilities. The low and high scenarios transform training log quantiles per creator. No calibrated campaign interval or trained prediction is available.

The comparison uses later follower snapshots for prices and the most-followed ordering only. The earlier fit window, keyword thresholds and active pool are identical for both strategies. Realized views stay in the offline evaluator. Unpublished paid posts score zero and keep their cost. Overlapping windows can reuse posts. All 150 unseen IDs were excluded. Keyword matching cannot substantiate audience or safety claims.

## Replay and tests

From the same root run:

    py -3.11 -m unittest discover -s tests -p test_stage4.py -v
    py -3.11 -m stage4.replay

PROVISIONAL realized views by date. Each pair gives usual-result planner / most-followed.

| 2019 | ₹10,00,000 | ₹6,00,000 |
|---|---:|---:|
| June 10 | 4,829,313 / 936,718 | 2,195,638 / 306,812 |
| June 17 | 3,305,674 / 1,689,339 | 1,620,280 / 485,241 |
| June 24 | 4,629,187 / 1,445,474 | 2,520,864 / 476,633 |
| July 1 | 3,830,668 / 947,741 | 1,882,580 / 310,923 |
| July 8 | 4,334,869 / 13,375,741 | 1,402,606 / 516,465 |
| Sum across windows | 20,929,711 / 18,395,013 | 9,621,968 / 2,096,074 |

All 20 rows matched the frozen spend, creator count, purchased post count and views. The evaluator checked the full budget plus all four campaign rules. The largest follower-ordered result on July 8 contributes 72.7% of its higher-budget sum. The accompanying CSV has exact spends, proxy estimates, realized views and optimizer timings. Timings exclude cold start.

Approval to proceed to Stage 5 is pending.
