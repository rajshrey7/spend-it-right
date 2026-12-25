# Expanded cohort and split v2

Prefix coverage is 22,811 of 136,470 reference channels (16.7150%). File order can bias the sample. Legacy malformed and skipped counts are unavailable. Scan counters include the initial replay.

At least 50% on topic qualified 4,061 candidates. Seed 42 sampled 4,000. The final cohort includes 1,500 creators and 649,448 posts.

Development 1350, held out 150. Python 3.11 Random.sample on sorted unique IDs, without replacement. Held-out counts by follower floor: {'10000': 74, '50000': 47, '1000000': 6, '250000': 23}.

All acceptance and leakage tests passed. Preliminary development eligibility uses earlier titles, tags and posting dates. Full development cohort selection can affect earlier dates.

- 2019-06-10 — 378 eligible
- 2019-06-17 — 386 eligible
- 2019-06-24 — 382 eligible
- 2019-07-01 — 379 eligible
- 2019-07-08 — 380 eligible

Training awaits approval. View visibility pending mentor response.
Prefix coverage 22,811/136,470 (16.7150%). File order can bias topic and channel shares. Original malformed and skipped counts are unavailable. 

Inspected 72,924,794 physical lines for channel structure. 136,443 channels had one run and 27 reappeared. Runs per creator and frequencies: {1: 136443, 2: 27}. The stop at line 12,000,000 falls on UCicByKVUvjcDmvJ_e--unOw, whose first line, final line and run count are [11999978, 12000184, 1]. Excluded 4 crossing channels before sampling. All selected channels end at or before the stop. Topic-qualified pool after exclusion: 4,061. The complete run ledger remains local in outputs/channel_runs.csv.

The writer rejected whole-valued decimal snapshots. The post-stop audit matched video, channel and date and retained exact nonnegative integral views, with no rounding. Pre-cutoff prefix quality counters: {'usable': 11545817, 'unusable': 56}. Only channel keys were examined outside the retained prefix.

## PROVISIONAL usual-result baseline

Prefix coverage 22,811/136,470 (16.7150%). Tuning only (June 10 through July 7). The 150 unseen creators were excluded. Snapshot policy with 7 days of delay, pending mentor review. Mean absolute error 0.780200 across 14,684 posts by 1,036 creators. Empirical central 80% range [-1.3593695112506725, 1.6643753526576677] from training reference targets. Tuning coverage 85.56%, mean width 3.023745. No fitted model.


## View recovery

Final prefix coverage 16.7150% of reference channels. Both cohorts used the same rule. Exact finite nonnegative whole count, signed SQLite integer storage. Both cohorts use view_parser.normalize.

| Cohort | Rows | Already valid | Recovered views | Still unusable views | Recovered posts | Still unusable posts | Unexplained |
|---|---:|---:|---:|---:|---:|---:|---:|
| legacy | 8,200,000 | 1,915,040 | 6,284,922 | 38 | 6,284,922 | 38 | 0 |
| extension | 3,345,873 | 0 | 3,345,855 | 18 | 3,345,855 | 18 | 0 |

View-only counts include posts without usable titles. Post counts require both title and views, before the study-window, category and boundary filters. A missing title and a missing count on the same post count once toward unusable posts.

Legacy reasons {'missing': 38}. Extension reasons {'missing': 18}. Legacy malformed/skipped counts remain unavailable. Cohorts use the first retained occurrence of each ID in source order. File-order bias remains.
