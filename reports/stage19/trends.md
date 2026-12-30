# Stage 19C | Does ranking improve Trend Scout?

**PROVISIONAL · development only · 16.715% YouNiverse channel prefix. Keep the existing LightGBM.** The selected ranker tied it at 23 hits in 50 picks. The best exploratory combination reached 25, ten short of the target of 35. These five overlapping dates were already used in earlier development.

## Method

The verified development projection reproduced the daily counts across 1,350 creators. The 80 locked topics matched the reviewed vocabulary and all qualified on every tuning date with at least ten posts over eight weeks. Historical fits used each week's available vocabulary. The future four-week log growth target uses a pseudocount of five. Hits count how many of ten ranked topics are among the fastest-growing fifth, with lexical ties.

For each forecast we use weekly post totals, distinct adopter counts, returning and new adopters within the lookback, concentration, volatility and changes in growth over one, two and four weeks. Inputs stop before forecast day. Truncating future counts and creator activity preserved every feature on all five dates. The optional second experiment adds regular posting and creator-specific volume with each creator's largest week removed.

Each LambdaRank group is one forecast date. Direct ranking rewards the fastest fifth. Graded ranking gives partial credit through the next two fifths. The ensemble averages ranks across both rankers and a growth regressor. Three rolling blocks of twelve earlier weeks selected the highest mean hit count. Each fit used only four-week outcomes completed by the block start. The last fit for all five tuning predictions used only outcomes through June 9, 2019.

## Results

| Hits /10 | Jun 10 | Jun 17 | Jun 24 | Jul 1 | Jul 8 | Mean |
|---|---:|---:|---:|---:|---:|---:|
| Last month | 3 | 1 | 0 | 0 | 1 | 1.0 |
| Random, seed 42 | 4 | 1 | 2 | 0 | 2 | 1.8 |
| Ridge | 1 | 5 | 2 | 5 | 5 | 3.6 |
| Active LightGBM | 5 | 5 | 3 | 6 | 4 | 4.6 |
| Direct ranker, selected | 4 | 6 | 3 | 6 | 4 | 4.6 |
| Graded ranker | 3 | 6 | 3 | 6 | 3 | 4.2 |
| Growth regression | 3 | 3 | 2 | 6 | 3 | 3.4 |
| Exploratory ensemble | 6 | 6 | 3 | 6 | 4 | 5.0 |

The direct model led the 36 earlier weeks at 4.67 versus 4.64 graded, 4.25 growth and 4.53 ensemble. Its tuning gain on June 17 offset its loss on June 10. The ensemble gained one hit on each of those dates and tied on the rest. Dropping one date at a time leaves a +0.25 to +0.50 gain over the active model. June 10 and 17 share 21 outcome days, so this sensitivity check cannot establish independent replication.

The additional persistence experiment reached 4.6 direct, 4.2 graded, 4.4 growth and 4.2 ensemble on tuning. Graded, growth and ensemble tied in the earlier backtest at 4.42, with graded first in declaration order. No persistence variant exceeded the active score.

## Reproduce

With the development projection and Stage 6 vintage and activity files installed, run

    python -B -m eval.topics19
    python -B -m eval.trend19

Outputs are local to work/research19. The active Scout, Caption and Auditor are unchanged.
