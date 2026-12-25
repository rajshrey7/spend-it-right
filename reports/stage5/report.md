# PROVISIONAL | Stage 5 development report

Seed 42. Frozen v2. Channel prefix coverage 16.7150%. Multi-date snapshot exception pending mentor ruling. File-order bias, incomplete original skip counts, differing accumulation times, overlapping campaigns and selection across the development window limit interpretation. No official unseen or final targets.


## PROVISIONAL | Review decision

Model-choice window. Caption MAE improvement 0.0155 [0.0074, 0.0262]. The paired interval is above zero.

Forward rehearsal. Caption MAE improvement 0.0089 [-0.0009, 0.0191]. The paired interval includes zero. An improvement over always-zero is inconclusive here.

Independent reconstruction matched every training and tuning target through July 7 to the frozen scorer. Creator IDs are grouping keys outside the feature matrix. The 150 official held-out creators stayed sealed. The June 10 strict availability gate makes June 2 the last publication used by the fitted predictors.

## PROVISIONAL | Status and dates

Development only. Both models fit 1,071,618 rows including partial-history copies from 1,350 creators. Training publications stop June 9 or earlier. The conservative June 10 plan availability gate ends June 2. Tuning spans June 10–July 7. Final correction rows span July 8–28 (10,938 targets from 977 creators). July 29–August 4 is outside every fit. No coverage score uses the rows which supplied its correction.

Caption is the scored mode. Plan omits target text. Risk replay uses plan only. Tuning uses selected models, so these numbers are optimistic. For an independent diagnostic, only June 10–13 selected temporary configurations. June 20–24 supplied the temporary correction and July 1–7 supplied the scores. The rehearsal is a single diagnostic and never supplies production corrections.

## PROVISIONAL | Paired creator bootstrap

Post-weighted estimates with 95% percentile CIs from 1,000 whole-creator draws. Models are fixed within draws. Differences use the same draws. Positive MAE difference favors LightGBM. Width is in natural-log units. Width and coverage use sorted quantiles. Zero uses training percentiles for the challenge reference. The forward rehearsal uses strictly mature training labels for the baseline.

## PROVISIONAL | June 10–July 7 | Model-choice rows

| Mode and history | Method | Posts / creators | MAE | Zero MAE minus method | Coverage % | Mean width |
|---|---|---:|---|---|---|---|
| caption10 | zero | 14684 / 1036 | 0.7802 [0.7350, 0.8264] | — | 85.5625 [83.7183, 87.2622] | 3.0237 [3.0237, 3.0237] |
| caption10 | model | 14684 / 1036 | 0.7647 [0.7238, 0.8069] | 0.0155 [0.0074, 0.0262] | 82.5797 [81.2983, 83.8786] | 2.6563 [2.5712, 2.7620] |
| caption3 | model | 14684 / 1036 | 0.7727 [0.7289, 0.8172] | 0.0075 [0.0039, 0.0115] | 83.6012 [82.1057, 85.0958] | 2.7729 [2.7138, 2.8367] |
| plan10 | model | 14684 / 1036 | 0.7667 [0.7266, 0.8096] | 0.0135 [0.0055, 0.0257] | 82.6069 [81.2227, 83.8120] | 2.6578 [2.5755, 2.7575] |
| plan3 | model | 14684 / 1036 | 0.7767 [0.7323, 0.8217] | 0.0035 [0.0014, 0.0056] | 83.5603 [82.0726, 84.9973] | 2.8077 [2.7513, 2.8721] |

## PROVISIONAL | July 1–7 | Independent forward rehearsal

| Mode and history | Method | Posts / creators | MAE | Zero MAE minus method | Coverage % | Mean width |
|---|---|---:|---|---|---|---|
| caption10 | zero | 3553 / 780 | 0.7625 [0.7147, 0.8196] | — | 86.3777 [84.1736, 88.3053] | 3.0270 [3.0270, 3.0270] |
| caption10 | raw | 3553 / 780 | 0.7535 [0.7051, 0.8073] | 0.0089 [-0.0009, 0.0191] | 82.0152 [79.8032, 83.9776] | 2.6164 [2.5409, 2.6936] |
| caption10 | symmetric | 3553 / 780 | 0.7535 [0.7051, 0.8073] | 0.0089 [-0.0009, 0.0191] | 82.0152 [79.8032, 83.9776] | 2.6164 [2.5409, 2.6936] |
| caption10 | separate | 3553 / 780 | 0.7535 [0.7051, 0.8073] | 0.0089 [-0.0009, 0.0191] | 82.0152 [79.8032, 83.9776] | 2.6164 [2.5409, 2.6936] |
| caption3 | raw | 3553 / 780 | 0.7563 [0.7092, 0.8123] | 0.0062 [0.0014, 0.0113] | 84.0698 [81.9254, 85.9341] | 2.7644 [2.7047, 2.8247] |
| caption3 | symmetric | 3553 / 780 | 0.7563 [0.7092, 0.8123] | 0.0062 [0.0014, 0.0113] | 84.0698 [81.9254, 85.9341] | 2.7644 [2.7047, 2.8247] |
| caption3 | separate | 3553 / 780 | 0.7563 [0.7092, 0.8123] | 0.0062 [0.0014, 0.0113] | 84.3513 [82.1792, 86.2272] | 2.7813 [2.7217, 2.8417] |
| plan10 | raw | 3553 / 780 | 0.7583 [0.7098, 0.8150] | 0.0041 [-0.0043, 0.0121] | 81.7619 [79.5641, 83.7523] | 2.6284 [2.5531, 2.7076] |
| plan10 | symmetric | 3553 / 780 | 0.7583 [0.7098, 0.8150] | 0.0041 [-0.0043, 0.0121] | 81.7619 [79.5641, 83.7523] | 2.6284 [2.5531, 2.7076] |
| plan10 | separate | 3553 / 780 | 0.7583 [0.7098, 0.8150] | 0.0041 [-0.0043, 0.0121] | 81.7619 [79.5641, 83.7523] | 2.6284 [2.5531, 2.7076] |
| plan3 | raw | 3553 / 780 | 0.7596 [0.7115, 0.8172] | 0.0028 [-0.0007, 0.0063] | 83.9854 [81.9114, 85.9155] | 2.8040 [2.7502, 2.8649] |
| plan3 | symmetric | 3553 / 780 | 0.7596 [0.7115, 0.8172] | 0.0028 [-0.0007, 0.0063] | 83.9854 [81.9114, 85.9155] | 2.8040 [2.7502, 2.8649] |
| plan3 | separate | 3553 / 780 | 0.7596 [0.7115, 0.8172] | 0.0028 [-0.0007, 0.0063] | 83.9854 [81.9114, 85.9155] | 2.8040 [2.7502, 2.8649] |

## PROVISIONAL | June 10–July 7 | Five-fold creator holdout proxy

| Mode and history | Method | Posts / creators | MAE | Zero MAE minus method | Coverage % | Mean width |
|---|---|---:|---|---|---|---|
| caption10 | zero | 14684 / 1036 | 0.7802 [0.7350, 0.8264] | — | 85.5625 [83.7183, 87.2622] | 3.0237 [3.0237, 3.0237] |
| caption10 | proxy | 14684 / 1036 | 0.7726 [0.7293, 0.8174] | 0.0076 [0.0037, 0.0115] | 82.5524 [81.1813, 83.9382] | 2.6794 [2.6075, 2.7613] |
| caption3 | proxy | 14684 / 1036 | 0.7765 [0.7313, 0.8220] | 0.0037 [0.0013, 0.0062] | 83.2403 [81.6355, 84.8846] | 2.7655 [2.7106, 2.8208] |
| plan10 | proxy | 14684 / 1036 | 0.7721 [0.7291, 0.8175] | 0.0081 [0.0041, 0.0128] | 82.7227 [81.4042, 84.0131] | 2.6812 [2.6069, 2.7669] |
| plan3 | proxy | 14684 / 1036 | 0.7771 [0.7321, 0.8224] | 0.0031 [0.0015, 0.0048] | 83.5399 [81.9783, 85.0330] | 2.8064 [2.7537, 2.8609] |

The proxy uses fixed 15-leaf fits. A creator belongs to exactly one excluded validation fold. The actual held-out 150 remain sealed. Only three earlier records reach the restricted predictor. The denominator is ten in the scorer.
- caption proxy three minus full MAE: 0.0038 [0.0005, 0.0073].
- plan proxy three minus full MAE: 0.0049 [0.0011, 0.0092].

## PROVISIONAL | Tail balance

Volatility is the earlier log-view IQR with cutpoints from mature training histories. Weekly groups start June 10, 17, 24 and July 1. Trigger separate tails if any tuning group exceeds a three-point tail gap. Rehearsal estimates cannot be used to change this choice. Values for each tail are miss rates. Calibration uses finite-sample ranks with nonnegative widening. No calibration-row coverage is reported.

| Mode | Interval | Group | Posts | Below | Above | Inside | Width |
|---|---|---|---:|---:|---:|---:|---:|
| caption10 | raw | Jun 10 | 3716 | 9.74% | 6.75% | 83.50% | 2.7094 |
| caption10 | raw | Jun 17 | 3690 | 10.60% | 6.59% | 82.82% | 2.6526 |
| caption10 | raw | Jun 24 | 3725 | 9.85% | 8.19% | 81.96% | 2.6449 |
| caption10 | raw | Jul 1 | 3553 | 10.19% | 7.80% | 82.02% | 2.6164 |
| caption10 | raw | low | 6584 | 10.22% | 7.28% | 82.50% | 2.0171 |
| caption10 | raw | middle | 4704 | 9.89% | 7.12% | 82.99% | 2.8004 |
| caption10 | raw | high | 3396 | 10.13% | 7.71% | 82.16% | 3.6958 |
| caption10 | symmetric | Jul 1 | 3553 | 10.19% | 7.80% | 82.02% | 2.6164 |
| caption10 | symmetric | low | 1623 | 9.98% | 7.52% | 82.50% | 2.0267 |
| caption10 | symmetric | middle | 1150 | 9.13% | 7.13% | 83.74% | 2.7530 |
| caption10 | symmetric | high | 780 | 12.18% | 9.36% | 78.46% | 3.6423 |
| caption10 | separate | Jul 1 | 3553 | 10.19% | 7.80% | 82.02% | 2.6164 |
| caption10 | separate | low | 1623 | 9.98% | 7.52% | 82.50% | 2.0267 |
| caption10 | separate | middle | 1150 | 9.13% | 7.13% | 83.74% | 2.7530 |
| caption10 | separate | high | 780 | 12.18% | 9.36% | 78.46% | 3.6423 |
| caption3 | raw | Jun 10 | 3716 | 9.23% | 6.14% | 84.63% | 2.8109 |
| caption3 | raw | Jun 17 | 3690 | 10.16% | 6.67% | 83.17% | 2.7571 |
| caption3 | raw | Jun 24 | 3725 | 9.07% | 8.38% | 82.55% | 2.7587 |
| caption3 | raw | Jul 1 | 3553 | 8.22% | 7.71% | 84.07% | 2.7644 |
| caption3 | raw | low | 9506 | 8.99% | 7.20% | 83.81% | 2.4131 |
| caption3 | raw | middle | 3379 | 10.80% | 7.31% | 81.89% | 3.1541 |
| caption3 | raw | high | 1799 | 7.12% | 7.17% | 85.71% | 3.9578 |
| caption3 | symmetric | Jul 1 | 3553 | 8.22% | 7.71% | 84.07% | 2.7644 |
| caption3 | symmetric | low | 2274 | 7.92% | 8.31% | 83.77% | 2.3912 |
| caption3 | symmetric | middle | 859 | 9.08% | 6.29% | 84.63% | 3.1770 |
| caption3 | symmetric | high | 420 | 8.10% | 7.38% | 84.52% | 3.9409 |
| caption3 | separate | Jul 1 | 3553 | 7.94% | 7.71% | 84.35% | 2.7813 |
| caption3 | separate | low | 2274 | 7.61% | 8.31% | 84.08% | 2.4082 |
| caption3 | separate | middle | 859 | 8.73% | 6.29% | 84.98% | 3.1939 |
| caption3 | separate | high | 420 | 8.10% | 7.38% | 84.52% | 3.9578 |
| plan10 | raw | Jun 10 | 3716 | 9.63% | 6.97% | 83.40% | 2.7089 |
| plan10 | raw | Jun 17 | 3690 | 10.35% | 6.94% | 82.71% | 2.6379 |
| plan10 | raw | Jun 24 | 3725 | 9.13% | 8.35% | 82.52% | 2.6546 |
| plan10 | raw | Jul 1 | 3553 | 10.47% | 7.77% | 81.76% | 2.6284 |
| plan10 | raw | low | 6584 | 9.87% | 7.55% | 82.58% | 2.0193 |
| plan10 | raw | middle | 4704 | 10.06% | 7.27% | 82.67% | 2.7829 |
| plan10 | raw | high | 3396 | 9.69% | 7.74% | 82.57% | 3.7223 |
| plan10 | symmetric | Jul 1 | 3553 | 10.47% | 7.77% | 81.76% | 2.6284 |
| plan10 | symmetric | low | 1623 | 10.29% | 7.89% | 81.82% | 2.0203 |
| plan10 | symmetric | middle | 1150 | 9.48% | 6.70% | 83.83% | 2.7713 |
| plan10 | symmetric | high | 780 | 12.31% | 9.10% | 78.59% | 3.6832 |
| plan10 | separate | Jul 1 | 3553 | 10.47% | 7.77% | 81.76% | 2.6284 |
| plan10 | separate | low | 1623 | 10.29% | 7.89% | 81.82% | 2.0203 |
| plan10 | separate | middle | 1150 | 9.48% | 6.70% | 83.83% | 2.7713 |
| plan10 | separate | high | 780 | 12.31% | 9.10% | 78.59% | 3.6832 |
| plan3 | raw | Jun 10 | 3716 | 9.12% | 6.57% | 84.31% | 2.8464 |
| plan3 | raw | Jun 17 | 3690 | 9.57% | 7.05% | 83.39% | 2.7869 |
| plan3 | raw | Jun 24 | 3725 | 8.97% | 8.46% | 82.58% | 2.7934 |
| plan3 | raw | Jul 1 | 3553 | 8.11% | 7.91% | 83.99% | 2.8040 |
| plan3 | raw | low | 9506 | 8.75% | 7.44% | 83.81% | 2.4426 |
| plan3 | raw | middle | 3379 | 10.59% | 7.34% | 82.07% | 3.1843 |
| plan3 | raw | high | 1799 | 6.89% | 8.06% | 85.05% | 4.0295 |
| plan3 | symmetric | Jul 1 | 3553 | 8.11% | 7.91% | 83.99% | 2.8040 |
| plan3 | symmetric | low | 2274 | 7.74% | 8.53% | 83.73% | 2.4265 |
| plan3 | symmetric | middle | 859 | 9.31% | 6.29% | 84.40% | 3.2064 |
| plan3 | symmetric | high | 420 | 7.62% | 7.86% | 84.52% | 4.0247 |
| plan3 | separate | Jul 1 | 3553 | 8.11% | 7.91% | 83.99% | 2.8040 |
| plan3 | separate | low | 2274 | 7.74% | 8.53% | 83.73% | 2.4265 |
| plan3 | separate | middle | 859 | 9.31% | 6.29% | 84.40% | 3.2064 |
| plan3 | separate | high | 420 | 7.62% | 7.86% | 84.52% | 4.0247 |

## PROVISIONAL | Frozen corrections

- caption10: separate, corrections [0.028525495112867283, 0.0], calibration n=10938, presort crossed rows on tuning 0.
- caption3: separate, corrections [0.0, 0.0], calibration n=10938, presort crossed rows on tuning 0.
- plan10: separate, corrections [0.028740958310427667, 0.0], calibration n=10938, presort crossed rows on tuning 0.
- plan3: separate, corrections [0.0, 0.0], calibration n=10938, presort crossed rows on tuning 0.

Smearing uses only forward errors, capping exp(y minus predicted median) before averaging within dispersion terciles. The two forward blocks begin February 1 and April 1. The production correction additionally includes independent July 8–28 residuals for the frozen model. No tuning labels used for model choice enter that mean.
- Cap 95%: threshold 8.6758, group factors [1.48314, 1.69442, 2.04856], n=77542.
- Cap 99%: threshold 44.4366, group factors [1.8395, 2.35817, 3.16708], n=77542.
- Cap 99.9%: threshold 425.9079, group factors [2.3386, 3.31481, 4.73927], n=77542.

## PROVISIONAL | Monthly drift

![Monthly log ratio](drift.png)

| Month | Posts | Creators | p10 | Median | p90 | Paired median change |
|---|---:|---:|---:|---:|---:|---:|
| 2016-10 | 5912 | 323 | -1.413975612954702 | -0.034683981329123245 | 1.8054528071858673 |  |
| 2016-11 | 12108 | 547 | -1.4299063954524662 | -0.005615694530146733 | 1.8063087360856134 | 0.025938373753431623 |
| 2016-12 | 13860 | 673 | -1.368693280524431 | -0.0010163093215506207 | 1.8421076871685016 | 0.005889974871735065 |
| 2017-01 | 14853 | 748 | -1.3393619695828187 | -0.02538207327141716 | 1.8140001249626785 | 0.0225685773118796 |
| 2017-02 | 14125 | 796 | -1.470302827844535 | -0.02109661660462551 | 1.7767155928442013 | -0.034943033588298374 |
| 2017-03 | 16006 | 848 | -1.5039975440211286 | -0.043036045333741224 | 1.8346614117980815 | -0.013558557634775727 |
| 2017-04 | 14948 | 889 | -1.347644678069188 | -0.014052059018766848 | 1.809866266199821 | 0.04466176564981868 |
| 2017-05 | 15419 | 913 | -1.3963675330351282 | -0.02288083178713756 | 1.7077499551097273 | 0.014783953516790741 |
| 2017-06 | 15748 | 940 | -1.4938071143201255 | -0.05421242379302074 | 1.762620014734121 | -0.002907245046027934 |
| 2017-07 | 15984 | 958 | -1.4683845934924273 | -0.0326811395767468 | 1.7128576785093574 | 0.04950124085759361 |
| 2017-08 | 17039 | 990 | -1.386094936113257 | -0.015206790357859457 | 1.9090034839073369 | -0.007275595056456335 |
| 2017-09 | 16302 | 1001 | -1.5333178995569152 | -0.04776336856163138 | 1.8967031987917764 | 0.0400104544623746 |
| 2017-10 | 17194 | 1039 | -1.4773254718836661 | -0.06635666087974684 | 1.7654490125314959 | 0.0010424118117427156 |
| 2017-11 | 17406 | 1049 | -1.573341245479217 | -0.0425067915948386 | 1.791561717239209 | 0.021310832188778578 |
| 2017-12 | 18122 | 1056 | -1.5424629400124947 | -0.05417100161917632 | 1.7814697257426184 | -0.01210114967757614 |
| 2018-01 | 17490 | 1080 | -1.3081202224197033 | -0.017121917716127266 | 1.7788349834088286 | 0.062020948883701355 |
| 2018-02 | 16238 | 1074 | -1.2977735757445568 | -0.04662255510086818 | 1.683798609083957 | -0.023433500670982044 |
| 2018-03 | 18524 | 1101 | -1.3395343661575614 | -0.055244769001078206 | 1.6188494182336388 | 0.02291037743252842 |
| 2018-04 | 17994 | 1101 | -1.2978673629173156 | -0.051388123665146834 | 1.6304598823775605 | -0.002108805045909934 |
| 2018-05 | 19432 | 1099 | -1.355691167142203 | -0.031102620040370392 | 1.620503279187763 | 0.07330251644411877 |
| 2018-06 | 19018 | 1117 | -1.3162348062417881 | -0.038670042293313195 | 1.6312757448464164 | -0.009146197774471398 |
| 2018-07 | 18879 | 1117 | -1.3018938596343763 | -0.030445481074712327 | 1.574801948310023 | 0.043163459658672756 |
| 2018-08 | 19570 | 1121 | -1.2733410217654089 | -0.03922071315328127 | 1.5826746971842989 | -0.02584812240539313 |
| 2018-09 | 19561 | 1131 | -1.4267929024089234 | -0.0680245859738065 | 1.608321817822243 | -0.0034079294255835724 |
| 2018-10 | 20205 | 1123 | -1.3780848068533473 | -0.057987794949956754 | 1.5467287988370462 | -0.004958592777010037 |
| 2018-11 | 19619 | 1116 | -1.2992829841302609 | -0.03679474440675366 | 1.5449053837161189 | 0.05052231796100068 |
| 2018-12 | 19623 | 1145 | -1.2876558865267966 | -0.017435061822101423 | 1.6236069393019623 | -0.006039507918492431 |
| 2019-01 | 18026 | 1114 | -1.2563431859298122 | -0.05546817144157788 | 1.5162990125935183 | 0.007046652193034908 |
| 2019-02 | 15935 | 1114 | -1.2208111081956714 | -0.05075807023814091 | 1.4197014198733109 | -0.012672485116379431 |
| 2019-03 | 17130 | 1102 | -1.229140077513064 | -0.03919743882876686 | 1.4576401762849882 | 0.04709513857584313 |
| 2019-04 | 16352 | 1087 | -1.2591699802158431 | -0.04190565451726634 | 1.4636285349889706 | -0.005206929091364096 |
| 2019-05 | 16296 | 1078 | -1.165420921713701 | -0.0473329785153079 | 1.360525554284528 | 0.0017105826585281717 |
| 2019-06 | 15752 | 1049 | -1.2012603780706808 | -0.05617381308595437 | 1.296929602371493 | -0.02111151323182512 |
| 2019-07 | 3553 | 780 | -1.1192548335483965 | -0.0349623710755985 | 1.286607162886253 | 0.022702809743077812 |
June and the first week of July move in opposite directions in the paired-creator comparison. The partial July month and single cumulative view measurement limit inference about view age.

## PROVISIONAL OPTIMISTIC | Budget and volatility sensitivity

Selected positive penalty 0.1 with a 99% cap from dates whose full outcomes mature before August 5: ['2019-06-10', '2019-06-17', '2019-06-24', '2019-07-01']. Index values: {'0.1': 8.097413237872537, '0.25': 7.7657952325874575, '0.5': 7.705273354869314, '0.75': 7.924861469179394}. The retrospective winner on all five dates was 0.1. These are development choices, not independent wins. No chosen penalty was retroactively assigned. The two budgets share a rating computed by adding each total divided by its matching follower comparison.

Each historical solve uses the precommitted 15-leaf plan candidate. Features, multipliers and activity were locked before outcomes. The raw q10 supplies the low proxy before production calibration. Sums of low estimates are risk proxies only. Four earlier blocks estimate publication probabilities. A missing purchased post earns zero. Adjacent evaluation windows overlap by 21 days. Terminal labels from July 29 through August 4 serve replay scoring only.

| Cap | Lambda | INR budget | Total views | Worst date views | Downside gap | Unfilled | Max spend share |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.95 | 0.1 | 1,000,000 | 18,016,841 | 2,960,261 | 31,947,383 | 0.00% | 30.00% |
| 0.95 | 0.1 | 600,000 | 9,803,205 | 1,402,606 | 19,859,249 | 6.56% | 20.00% |
| 0.95 | 0.25 | 1,000,000 | 18,016,841 | 2,960,261 | 31,947,383 | 0.00% | 30.00% |
| 0.95 | 0.25 | 600,000 | 9,286,453 | 1,402,606 | 19,760,607 | 6.56% | 20.00% |
| 0.95 | 0.5 | 1,000,000 | 18,016,841 | 2,960,261 | 31,947,383 | 0.00% | 30.00% |
| 0.95 | 0.5 | 600,000 | 9,286,453 | 1,402,606 | 19,760,607 | 6.56% | 20.00% |
| 0.95 | 0.75 | 1,000,000 | 18,747,844 | 2,871,379 | 31,188,101 | 1.47% | 30.00% |
| 0.95 | 0.75 | 600,000 | 9,937,309 | 1,620,280 | 19,394,927 | 6.78% | 20.00% |
| 0.99 | 0.1 | 1,000,000 | 18,078,731 | 3,291,051 | 48,786,743 | 0.00% | 30.00% |
| 0.99 | 0.1 | 600,000 | 9,539,540 | 1,402,606 | 29,977,648 | 2.99% | 20.00% |
| 0.99 | 0.25 | 1,000,000 | 17,599,549 | 2,960,261 | 48,420,753 | 0.00% | 30.00% |
| 0.99 | 0.25 | 600,000 | 9,166,516 | 1,402,606 | 29,864,565 | 4.48% | 20.00% |
| 0.99 | 0.5 | 1,000,000 | 17,487,201 | 2,960,261 | 48,153,040 | 1.54% | 30.00% |
| 0.99 | 0.5 | 600,000 | 9,106,272 | 1,402,606 | 29,790,860 | 6.15% | 20.00% |
| 0.99 | 0.75 | 1,000,000 | 18,016,841 | 2,960,261 | 47,892,464 | 0.00% | 30.00% |
| 0.99 | 0.75 | 600,000 | 9,286,453 | 1,402,606 | 29,234,951 | 6.56% | 20.00% |
| 0.999 | 0.1 | 1,000,000 | 26,204,477 | 3,048,682 | 76,447,224 | 0.00% | 30.00% |
| 0.999 | 0.1 | 600,000 | 9,912,006 | 1,346,307 | 46,357,938 | 0.00% | 20.00% |
| 0.999 | 0.25 | 1,000,000 | 26,189,375 | 3,033,580 | 76,354,883 | 0.00% | 30.00% |
| 0.999 | 0.25 | 600,000 | 9,810,060 | 1,244,361 | 46,310,846 | 0.00% | 20.00% |
| 0.999 | 0.5 | 1,000,000 | 25,922,913 | 3,033,580 | 75,758,785 | 0.00% | 30.00% |
| 0.999 | 0.5 | 600,000 | 9,640,027 | 1,244,361 | 46,004,218 | 1.59% | 20.00% |
| 0.999 | 0.75 | 1,000,000 | 17,487,201 | 2,960,261 | 72,418,292 | 1.54% | 30.00% |
| 0.999 | 0.75 | 600,000 | 9,166,516 | 1,402,606 | 44,713,658 | 4.48% | 20.00% |

The replay retains the Stage 4 publication probability convention, including publications exactly 28, 56 and 84 days before the plan. Strict outcome availability still applies to the estimated views.

| Budget (INR) | Selected replay views | Stage 3 usual views | Most-followed views |
|---:|---:|---:|---:|
| 1,000,000 | 18,078,731 | 20,929,711 | 18,395,013 |
| 600,000 | 9,539,540 | 9,621,968 | 2,096,074 |

See plans.csv for all date-level spend, actual, missing-slot and low-end estimates. The planner API and UI remain unchanged until review. No Stage 6 agents or LLM requests.