# Stage 20D | Caption transfer and adaptive intervals

**PROVISIONAL · development only · YouNiverse channel prefix 16.715%.** This is a repeated comparison on an established development proxy. Past posts suggest but do not prove future results.

## Decision

**Promote Transfer + scale L1 on the development branch.** The team lead set a July proxy MAE tolerance of 0.005 after reviewing the experiment. On 356 July proxy posts the increase was 0.6383206566775105 − 0.6336432921585614 = 0.004677364518949068, inside that tolerance. This supersedes the initial recommendation to keep 20A. The candidate missed the original proxy lift and width targets. Seen lift reached 21.72%. Proxy lift reached 14.50%, with the paired interval for the improvement spanning zero. It improved two of the three smaller panels. All three panel intervals for that variant included zero.

The two-seed stack reduced width below 2.00 for both groups. Its July proxy MAE increased by 0.02363 (95% paired interval for the increase 0.00888–0.03875), and coverage fell to 78.65%. The equal blend also fell short on proxy coverage at 78.09%.

The offline suite passed 224 tests with 13 warnings, including five new checks for time boundaries, creator separation, feature masking and calibration.

## Protocol

- Training outcomes end June 2, 2019. Tuning MAE covers June 10–July 7. Only June 10–23 calibration outcomes enter the interval correction. July 1–7 measures coverage and mean width on separate rows. The seven-day maturity rule applies to historical outcomes. The established YouNiverse snapshot assumption still applies to views.
- The primary proxy holds out 135 development creators. Of these, 100 supply qualifying tuning posts. The primary seen group evaluates later posts by training creators. Panels A–C each split 405 other creators into 270 training, 45 calibration and 90 validation creators. The smaller panels use the original panel-specific 20A controls. Each panel receives its own embedding fit, donor pool and supervised models.
- MAE and width use natural log ratios to the usual ten mature posts. Positive MAE saved means lower error than 20A. Intervals use 1,000 paired creator bootstrap draws with seed 42. They describe sampling variation on these cohorts and omit uncertainty from repeated experimentation.
- The review targets are 19–20% proxy lift, at least 21.22% seen lift, 79–82% July coverage and mean width below 2.00. Volatility groups split at the training median of the standard deviation of the latest ten mature log views.

## Experimental choices

1. The offline embedding uses 48 latent semantic dimensions from a truncated SVD of hashed word unigrams and bigrams. Each basis uses only training creators' early titles through day −607 relative to January 1, 2019. Rows before day −600 have missing semantic features. This trades recency of vocabulary for a fixed historical representation. No pretrained sentence encoder was available locally.
2. Within each creator, top-three and top-ten cosine neighbors supply the mean, median and standard deviation of prior log ratios and maximum similarity. Only prior rows with a defined usual result can be donors. The cross-creator prior uses approximate retrieval with two fixed hash tables, up to 192 mature candidates and exact cosine reranking of the shortlist. It excludes the query creator and every nontraining donor.
3. Four creator folds supply Ridge scores on hashed titles and dense vectors. The training scores use expanding 120-day blocks with mature labels only. Each tuning creator seen in training excludes its own fold. New creators use the whole training pool.
4. Historical channel size uses weekly subscriber observations buffered at least 14 days. The prior features cover 515,974 rows. Video length assumes a proposed duration is available at caption time. The five closest durations within 25% among 100 mature candidates supply residual features on 526,187 rows. Duration is an experimental input outside the current caption interface.
5. The stack uses 90-day half-life weights. One third of originals also receive a half-weight example restricted to 3, 5, 10 or 20 visible posts. History depth is masked below ten. The target retains the official ten-post denominator. The two LightGBM seeds are 42 and 137. Each fits the 0.1, 0.5 and 0.9 quantiles and Huber regression. A Ridge combiner learns from a chronological tail of training data. CatBoost was unavailable.
6. Normalized CQR divides the larger signed endpoint miss by predicted width plus 0.000001, takes the finite-sample 80% quantile and scales the correction by each post's width. The equal blend averages raw 20A and stack quantiles before this correction. Transfer L1 and Transfer + scale L1 are follow-up checks after seeing panel A. They adjust the 20A midpoint by half the change in the original absolute-error learner and preserve its raw endpoints before applying normalized CQR.

## Reproduction

On the prepared development checkout with the Stage 17–20A feature caches and source index, run the following modules with Python 3.11. The duration join uses only verified development positions. Fitted model weights stay outside the application.

```text
python -B -m eval.duration20
python -B -m eval.dense20
python -B -m eval.control20d
python -B -m eval.intel20d
python -B -m eval.ablation20d
python -B -m eval.report20d
python -B -m eval.train20d
python -B -m eval.verify20d
```

The active scorer checks the local asset manifest against config/selected20d.sha256. Verification repeats the paired comparison on the development features and checks direct history-based scoring on six creators. Unavailable historical duration or subscriber inputs stay missing. The reported numbers use the observed metadata coverage above.

## Matched results

### Seen · 13,323 tuning posts · 3,197 July checks

| Variant | MAE | Lift vs usual | MAE saved vs 20A (95% CI) | July MAE | July coverage | Width |
|---|---:|---:|---:|---:|---:|---:|
| 20A | 0.61872 | 21.22% | — | 0.60939 | 80.58% | 2.0621 |
| 20A + normalized CQR | 0.61872 | 21.22% | +0.00000 [+0.00000, +0.00000] | 0.60939 | 79.70% | 2.0204 |
| 20D stack | 0.62347 | 20.61% | -0.00475 [-0.01019, +0.00074] | 0.61416 | 80.33% | 1.9536 |
| Equal blend | 0.61789 | 21.32% | +0.00083 [-0.00183, +0.00360] | 0.60873 | 79.57% | 1.9358 |
| Transfer L1 | 0.61784 | 21.33% | +0.00088 [-0.00012, +0.00187] | 0.60754 | 79.70% | 2.0204 |
| Transfer + scale L1 | 0.61474 | 21.72% | +0.00398 [+0.00257, +0.00535] | 0.60457 | 79.70% | 2.0204 |

| July checks | MAE saved vs 20A (95% CI) | Lower volatility coverage | Higher volatility coverage |
|---|---:|---:|---:|
| 20A | +0.00000 [+0.00000, +0.00000] | 81.60% (1,951) | 78.97% (1,246) |
| 20A + normalized CQR | +0.00000 [+0.00000, +0.00000] | 80.73% (1,951) | 78.09% (1,246) |
| 20D stack | -0.00477 [-0.01381, +0.00424] | 79.75% (1,951) | 81.22% (1,246) |
| Equal blend | +0.00066 [-0.00389, +0.00543] | 79.70% (1,951) | 79.37% (1,246) |
| Transfer L1 | +0.00185 [-0.00011, +0.00402] | 80.73% (1,951) | 78.09% (1,246) |
| Transfer + scale L1 | +0.00482 [+0.00245, +0.00734] | 80.73% (1,951) | 78.09% (1,246) |

### Proxy · 1,361 tuning posts · 356 July checks

| Variant | MAE | Lift vs usual | MAE saved vs 20A (95% CI) | July MAE | July coverage | Width |
|---|---:|---:|---:|---:|---:|---:|
| 20A | 0.62578 | 14.27% | — | 0.63364 | 81.46% | 2.0699 |
| 20A + normalized CQR | 0.62578 | 14.27% | +0.00000 [+0.00000, +0.00000] | 0.63364 | 80.62% | 2.0280 |
| 20D stack | 0.63683 | 12.75% | -0.01105 [-0.02498, +0.00504] | 0.65727 | 78.65% | 1.9537 |
| Equal blend | 0.62750 | 14.03% | -0.00172 [-0.00888, +0.00683] | 0.64178 | 78.09% | 1.9396 |
| Transfer L1 | 0.62621 | 14.21% | -0.00043 [-0.00278, +0.00200] | 0.63706 | 80.62% | 2.0280 |
| Transfer + scale L1 | 0.62410 | 14.50% | +0.00168 [-0.00256, +0.00610] | 0.63832 | 80.62% | 2.0280 |

| July checks | MAE saved vs 20A (95% CI) | Lower volatility coverage | Higher volatility coverage |
|---|---:|---:|---:|
| 20A | +0.00000 [+0.00000, +0.00000] | 79.58% (240) | 85.34% (116) |
| 20A + normalized CQR | +0.00000 [+0.00000, +0.00000] | 79.17% (240) | 83.62% (116) |
| 20D stack | -0.02363 [-0.03875, -0.00888] | 76.67% (240) | 82.76% (116) |
| Equal blend | -0.00814 [-0.01655, +0.00019] | 76.25% (240) | 81.90% (116) |
| Transfer L1 | -0.00342 [-0.00841, +0.00142] | 79.17% (240) | 83.62% (116) |
| Transfer + scale L1 | -0.00468 [-0.01435, +0.00358] | 79.17% (240) | 83.62% (116) |

### A · 1,095 tuning posts · 217 July checks

| Variant | MAE | Lift vs usual | MAE saved vs 20A (95% CI) | July MAE | July coverage | Width |
|---|---:|---:|---:|---:|---:|---:|
| 20A | 0.63047 | 22.33% | — | 0.59180 | 85.71% | 2.1465 |
| 20A + normalized CQR | 0.63047 | 22.33% | +0.00000 [+0.00000, +0.00000] | 0.59180 | 86.18% | 2.1605 |
| 20D stack | 0.64931 | 20.01% | -0.01884 [-0.03448, -0.00059] | 0.59977 | 88.02% | 2.2983 |
| Equal blend | 0.63558 | 21.70% | -0.00512 [-0.01353, +0.00438] | 0.58980 | 87.56% | 2.2001 |
| Transfer L1 | 0.62809 | 22.62% | +0.00237 [-0.00295, +0.00733] | 0.59236 | 86.18% | 2.1605 |
| Transfer + scale L1 | 0.62420 | 23.10% | +0.00627 [-0.00092, +0.01365] | 0.59432 | 86.18% | 2.1605 |

### B · 1,153 tuning posts · 237 July checks

| Variant | MAE | Lift vs usual | MAE saved vs 20A (95% CI) | July MAE | July coverage | Width |
|---|---:|---:|---:|---:|---:|---:|
| 20A | 0.76314 | 19.20% | — | 0.60665 | 83.97% | 2.2019 |
| 20A + normalized CQR | 0.76314 | 19.20% | +0.00000 [+0.00000, +0.00000] | 0.60665 | 73.84% | 1.7688 |
| 20D stack | 0.75349 | 20.22% | +0.00965 [-0.01556, +0.02533] | 0.59562 | 73.84% | 1.7421 |
| Equal blend | 0.75512 | 20.05% | +0.00802 [-0.00539, +0.01658] | 0.59590 | 73.42% | 1.7189 |
| Transfer L1 | 0.77064 | 18.40% | -0.00749 [-0.01237, +0.00009] | 0.59939 | 73.84% | 1.7688 |
| Transfer + scale L1 | 0.76531 | 18.97% | -0.00216 [-0.00523, +0.00229] | 0.59961 | 73.84% | 1.7688 |

### C · 1,001 tuning posts · 246 July checks

| Variant | MAE | Lift vs usual | MAE saved vs 20A (95% CI) | July MAE | July coverage | Width |
|---|---:|---:|---:|---:|---:|---:|
| 20A | 0.55104 | 13.63% | — | 0.51699 | 85.77% | 2.0063 |
| 20A + normalized CQR | 0.55104 | 13.63% | +0.00000 [+0.00000, +0.00000] | 0.51699 | 74.39% | 1.5590 |
| 20D stack | 0.54953 | 13.86% | +0.00151 [-0.00807, +0.01080] | 0.50711 | 77.64% | 1.5205 |
| Equal blend | 0.54850 | 14.02% | +0.00254 [-0.00219, +0.00698] | 0.51011 | 78.46% | 1.5403 |
| Transfer L1 | 0.55214 | 13.45% | -0.00111 [-0.00524, +0.00268] | 0.51865 | 74.39% | 1.5590 |
| Transfer + scale L1 | 0.54865 | 14.00% | +0.00238 [-0.00228, +0.00748] | 0.51295 | 74.39% | 1.5590 |
