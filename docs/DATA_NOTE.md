# Data note for review | Split v2 PROVISIONAL

Manoel Horta Ribeiro and Robert West, [YouNiverse](https://doi.org/10.5281/zenodo.4650046), Zenodo, April 2021. The record specifies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered, deduplicated and aggregated the metadata. Third-party video rights remain with their owners.

The compressed channel reference is 5,960,728 bytes and the video metadata is 13,636,127,630 bytes. The channel reference contains 136,470 entries. Selection uses individual pre-cutoff video categories. Later follower snapshots serve pricing and the follower baseline only.

Training starts October 1, 2016 and ends June 9, 2019. Tuning spans June 10–August 4, with June 10–July 7 for model choice and July 8–28 reserved for calibration. The planned final window is August 5–September 29, 2019. Mentor Q&A is unavailable. The 2019-09-29 YouNiverse anchor and seven-day visibility lag are documented assumptions. The 29 Oct through 23 Nov 2019 crawl can bias comparisons. Monthly drift check in reports/stage5/monthly.csv shows median log ratios of -0.0562 in June and -0.0350 in July 1-7. Partial months and creator mix limit interpretation. No test outcomes are used here.

Seed 42 selects 4,000 from the channels with at least half of retained earlier videos in the configured categories. The study requires 40 usable posts and 12 months of history. The 10% unseen draw uses sorted IDs and a minimum-two-per-populated-band fallback where feasible. The previous split is superseded. The v2 manifest identifies the exact roster used for comparison.

The earlier prefix covered 11.77% of the channel reference. Expanded prefix coverage is 16.715%. File order, English-language selection, subscriber thresholds, deleted videos, missing counts, and longer accumulation times for older posts limit interpretation. Legacy skipped and malformed counts are unavailable. Eligibility is preliminary because selection uses the development window. Crawl-time views are cumulative snapshots. The challenge permits reporting historical association only.


## Stage 8 | Human audit pending
The blind export has 200 pre-choice development titles. No reviewed pair has been received. Relevance and avoidance remain rule-based. Automated drafts do not count as human validation. Thresholds remain unchanged. Independently append gaming_headset and violence_adult as binary fields to both original CSVs in original order. A third file in that format resolves disagreements. Importing human judgements evaluates the existing rules and never silently promotes a revised brief.
