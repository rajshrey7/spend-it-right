# Stage 17B | Do weekly statistics improve forecasts?

**PROVISIONAL · post-freeze development research**

The original final results were already known. This experiment cannot replace the
competition evaluation. No new holdout was opened, no deployed models changed,
and no additional official marks are claimed.

The main gain comes from comparing a title with individual past episodes.
Weekly statistics alone showed no clear benefit. Keep the title-only addition
as the simpler research candidate. Keep the existing Plan model unchanged.

## Matched tuning results

Mean absolute error on log view ratios. Lower is better. Intervals measure
baseline MAE minus candidate MAE over 1,000 paired creator resamples, seed 42.

| Candidate | Stage 9A | Candidate MAE | 95% interval for gain | July 1–7 MAE |
|---|---:|---:|---:|---:|
| Plan + weekly | 0.76270 | 0.76202 | −0.00211 to 0.00346 | 0.74952 |
| Caption + weekly | 0.74937 | 0.74911 | −0.00365 to 0.00390 | 0.73714 |
| Caption + recurring titles | 0.74937 | 0.66523 | 0.07033 to 0.09918 | 0.64187 |
| Caption + both | 0.74937 | 0.66387 | 0.07170 to 0.10053 | 0.64114 |

Adding weekly metrics to recurring titles improved MAE by 0.00136
(95% interval 0.00029 to 0.00238). That small incremental benefit needs
independent confirmation. These exploratory intervals do not adjust for multiple
comparisons or shared calendar shocks. July 1–7 is part of tuning.

| Week starting | Posts | Caption reference | Recurring titles | Both |
|---|---:|---:|---:|---:|
| June 10 | 3,716 | 0.73014 | 0.64122 | 0.64200 |
| June 17 | 3,690 | 0.76742 | 0.68789 | 0.68562 |
| June 24 | 3,725 | 0.75892 | 0.68902 | 0.68582 |
| July 1 | 3,553 | 0.74071 | 0.64187 | 0.64114 |

## Method and limits

- The verified development projection uses 16.715% prefix coverage with possible
  file-order bias. Training used 535,809 posts through June 2, 2019. Tuning
  used 14,684 posts from 1,036 development creators, June 10–July 7.
- Each candidate uses the same 28-leaf LightGBM median specification. Compare
  with saved Stage 9A forecasts. No candidate intervals were fitted. No budget
  replay or claims about realized views follow from these errors.
- Caption compares the current title against up to 50 earlier titles with
  outcomes at least seven days old. The original training-only TF-IDF vocabulary
  measures similarity. Four features capture the strongest match, total weight,
  weighted log deviation from usual views and weighted absolute deviation.
  Those features cannot be used when buying a future post with no known title.
- Weekly statistics use three backward snapshots spaced four weeks apart, each
  no more than six days stale at its lookup date. The newest must be at least
  14 days old. Use historical subscriber growth, changes in view gains and
  creator-relative scale. Missing observations stay missing. Weekly histories
  covered 498,590 training posts and 14,266 tuning posts. Archived time labels
  do not prove exact historical availability. The original multi-date YouNiverse
  crawl and seven-day post visibility assumption remain limitations.

## Reproduction in the prepared research workspace

Use the original private development projection, Stage 5 matrix and Stage 9A
artifacts including history.npy. Download
[YouNiverse weekly channel data](https://zenodo.org/records/4650046/files/df_timeseries_en.tsv.gz)
to `work/df_timeseries_en.tsv.gz`. Verified size 571,058,429 bytes, MD5
`689cf552e2a2c906ab7e41c01b2a8627`. Source: Ribeiro and West,
[YouNiverse](https://doi.org/10.5281/zenodo.4650046), CC BY 4.0.
The loader restricts parsing to the development roster and dates through
June 23, 2019 before reading metrics. Only derived local caches go under work.

```text
python -B -m eval.channel_history text
python -B -m eval.channel_history weekly
python -B -m eval.channel_history compare
```

Tools used were Python, NumPy, PyArrow, SciPy, scikit-learn, LightGBM, pytest
and OpenAI Codex. No Gemini requests were made.
