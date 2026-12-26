# Stage 9 development experiments

PROVISIONAL. Base adac5e0. Prefix coverage 16.715%, snapshot lag assumption seven days, historical cumulative counts. The five campaigns overlap. This branch stores research scripts and aggregate output only. Production selection is unchanged. No final-period reads or held-out cohort required. Run in a development-only checkout with the frozen work directory and no live provider enabled.

## Replay

Use Python 3.11 with the existing Stage 5 dependencies and scikit-learn 1.5.2, joblib 1.6.0, threadpoolctl 3.8.0 and cloudpickle 3.1.3 in an isolated environment. The experiment used the work/stage9deps overlay. Run in order from the repository root in PowerShell.

    py -3.11 -B -m eval.stage9.intel
    py -3.11 -B -m eval.stage9.campaign
    py -3.11 -B -m eval.stage9.planner | Set-Content work/eb9.log -Encoding ascii
    py -3.11 -B -m eval.stage9.summary

Intel reads Stage 5 full-history rows and joins derived features on sorted development post order. Historical outcomes have seven days of lag. A fixed 125,000-row sample of mature training examples supplies 3/5/10/20 recency-weighted medians, dispersion, skew, cadence and short/long differences. Caption adds 24 latent text dimensions and similarity to the last ten visible titles. TF-IDF and SVD fit on training rows only. Plan drops candidate text. LightGBM tests 12 and 28 leaves. The median ensemble weights the 28-leaf fit 80%, Ridge 10%, and absolute-error ExtraTrees 10%. Outer quantiles remain LightGBM. Stage 5 uses saved 31-leaf predictions. The gain intervals below use 3,000 paired bootstrap replicates over 1,036 creators. Positive gains mean lower MAE. Interval rehearsal fits symmetric conformal adjustments on June 20?24 and measures July 1?7 on log ratios. The same creators contribute repeated posts. The July slice belongs to tuning and model comparisons are exploratory, with no adjustment for screening variants.

The Auditor compares 14-day local ranks to adjacent 42-day flanks. The fourth signal joins the frozen three by maximum percentile. Logistic regression excludes both the test seed fold and test creator fold in each of 25 fits. Historical clean percentiles are shared frozen inputs. Bootstrap resamples 100 seeds 10,000 times conditional on fitted out-of-fold scores. Component order is spike, deletion, title swap, total. Intervals are total, gain over jump, gain over frozen.

Planner uses four disjoint age bins 1?28 through 85?112 inclusive. Shrinkage weight is 1/(1 + strength ? variance / (n ? prior variance)). Creator variance uses up to 30 mature log views, prior variance uses the cross-sectional log forecast multipliers. Expected views move toward usual. The penalty stays 0.10 with lower bound clipped to the new expectation. The simulator moves conditional locations by the same fraction and replays the historical volatility groups. Each run has 2,000 draws. Default strength 0.5 applies until the June 10 first-week proxy matures. That proxy favors 0.5 over 2, so the coefficient stays 0.5. No complete 28-day outcome matures in time. All alternatives lock before scoring. Usual uses the Stage 3 risk scores with matched review. Popular uses the follower heuristic. Usual and popular simulations use usual-centered historical errors. Each output pair gives views and interval inclusion, ordered frozen, shifted bins, shrinkage with shifted bins, usual and popular. Summary rows give sums and paired change intervals against frozen for each variant, resampling the five date pairs in all 3,125 ordered combinations. Coverage differences are in counts. Both budgets share dates. Summed views can double count.

No campaign interval recovered the desired coverage for the learned arms. Only Intel warrants further review. Given the variant search and the July-only uncertainty against zero in Plan mode, hold production promotion.
