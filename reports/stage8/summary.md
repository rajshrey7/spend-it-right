# Tuning replay | PROVISIONAL

PROVISIONAL · YouNiverse snapshot assumption: 2019-09-29 anchor, seven-day lag. Mentor Q&A unavailable. Crawl 29 Oct–23 Nov 2019. Prefix coverage 16.715%. Monthly drift check: median log ratio −0.0562 in June vs −0.0350 in July 1–7 (partial month). Historical associations only. Brief fit is rule-based; human labels pending.

Fixed 99th percentile, penalty 0.10, same deterministic fixture policy on all arms: restrict high distrust or borderline avoidance to one slot and retain relevance-only cases. Seeds 42 through 46. Altered histories are drawn once per date before budget eligibility, rounded to nearest creator. Three spikes, three deletions and four title swaps per complete ten, cycling through the remaining positions. Eligibility, first-slot scores, publication activity, brief match, creator topic mix and distrust are recomputed. The global dated forecast and clean historical reference stay locked. Any altered purchase earns zero. The 28-day windows overlap by 21 days.

Positive difference favors full. Paired 95% percentile intervals resample five entire dates with replacement 1,000 times and compare summed views. Because windows overlap and the sample is small these intervals describe replay variability only. Missing slots and altered purchases earn zero. Coverage is descriptive across five plans; repeated views are possible. The usual-result estimate uses its own historical interval with a training-only lower quantile. For the simulated usual range the empirical Intel errors are replaced by the baseline log outcomes.

|Stress|INR|Variant|Views|Full less variant [95%]|Altered INR|Clean restrictions|Missing / slots|Inside|Mean width|
|---|---:|---|---:|---|---:|---:|---|---|---:|
|False|600000|full|9,163,613|+0 [0, 0]|0|22|1/57|1/5|12,212,685|
|False|600000|minus_trend|9,163,613|+0 [0, 0]|0|9|1/57|1/5|12,212,685|
|False|600000|minus_intel|12,924,566|-3,760,953 [-7,825,276, 303,370]|0|20|5/63|2/5|14,662,243|
|False|600000|minus_auditor|9,539,540|-375,927 [-964,637, 212,815]|0|4|2/67|0/5|13,628,356|
|False|1000000|full|24,696,387|+0 [0, 0]|0|19|2/61|2/5|17,742,094|
|False|1000000|minus_trend|24,696,387|+0 [0, 0]|0|8|2/61|2/5|17,742,094|
|False|1000000|minus_intel|18,006,578|+6,689,809 [0, 20,019,735]|0|19|2/56|1/5|22,132,450|
|False|1000000|minus_auditor|18,078,731|+6,617,656 [-1,778,489, 20,169,580]|0|2|0/76|0/5|19,909,979|
|True|600000|full|8,797,383|+0 [0, 0]|184,000|14|1/61|—|—|
|True|600000|minus_auditor|9,177,496|-380,113 [-767,178, 6,952]|312,000|0|4/65|—|—|
|True|1000000|full|23,081,642|+0 [0, 0]|484,000|13|1/54|—|—|
|True|1000000|minus_auditor|22,941,429|+140,213 [-2,652,960, 3,369,464]|664,000|0|4/79|—|—|

|Date|Budget|Stress|Variant|Views|Spend|Altered spend|10th–90th|
|---|---:|---|---|---:|---:|---:|---|
|2019-06-10|600000|False|full|1,963,885|600,000|0|3,130,586–22,578,409|
|2019-06-10|600000|False|minus_trend|1,963,885|600,000|0|3,130,586–22,578,409|
|2019-06-10|600000|False|minus_intel|3,796,206|596,000|0|3,407,646–22,929,002|
|2019-06-10|600000|False|minus_auditor|2,109,028|600,000|0|3,603,241–26,038,485|
|2019-06-10|1000000|False|full|3,051,006|1,000,000|0|4,630,175–27,522,105|
|2019-06-10|1000000|False|minus_trend|3,051,006|1,000,000|0|4,630,175–27,522,105|
|2019-06-10|1000000|False|minus_intel|3,051,006|1,000,000|0|4,954,784–33,100,995|
|2019-06-10|1000000|False|minus_auditor|3,439,443|992,000|0|5,208,751–33,805,554|
|2019-06-17|600000|False|full|1,683,229|600,000|0|3,083,124–21,048,469|
|2019-06-17|600000|False|minus_trend|1,683,229|600,000|0|3,083,124–21,048,469|
|2019-06-17|600000|False|minus_intel|3,536,733|596,000|0|3,303,059–20,839,556|
|2019-06-17|600000|False|minus_auditor|1,888,127|600,000|0|3,509,957–24,268,782|
|2019-06-17|1000000|False|full|3,263,697|1,000,000|0|4,652,635–28,291,880|
|2019-06-17|1000000|False|minus_trend|3,263,697|1,000,000|0|4,652,635–28,291,880|
|2019-06-17|1000000|False|minus_intel|3,263,697|1,000,000|0|4,788,445–33,023,857|
|2019-06-17|1000000|False|minus_auditor|3,305,674|1,000,000|0|4,922,782–30,170,811|
|2019-06-24|600000|False|full|2,306,035|596,000|0|2,254,131–11,693,917|
|2019-06-24|600000|False|minus_trend|2,306,035|596,000|0|2,254,131–11,693,917|
|2019-06-24|600000|False|minus_intel|2,126,208|600,000|0|2,826,397–15,296,741|
|2019-06-24|600000|False|minus_auditor|2,196,955|596,000|0|2,652,402–12,118,497|
|2019-06-24|1000000|False|full|3,724,158|1,000,000|0|4,188,437–18,543,053|
|2019-06-24|1000000|False|minus_trend|3,724,158|1,000,000|0|4,188,437–18,543,053|
|2019-06-24|1000000|False|minus_intel|3,699,312|1,000,000|0|4,099,837–21,742,489|
|2019-06-24|1000000|False|minus_auditor|4,203,977|1,000,000|0|4,322,156–20,478,111|
|2019-07-01|600000|False|full|2,012,723|600,000|0|2,254,718–9,494,194|
|2019-07-01|600000|False|minus_trend|2,012,723|600,000|0|2,254,718–9,494,194|
|2019-07-01|600000|False|minus_intel|1,814,052|596,000|0|2,655,140–14,953,200|
|2019-07-01|600000|False|minus_auditor|1,942,824|596,000|0|2,586,882–10,382,619|
|2019-07-01|1000000|False|full|10,353,650|1,000,000|0|3,358,406–17,955,703|
|2019-07-01|1000000|False|minus_trend|10,353,650|1,000,000|0|3,358,406–17,955,703|
|2019-07-01|1000000|False|minus_intel|3,688,687|992,000|0|4,145,872–22,796,090|
|2019-07-01|1000000|False|minus_auditor|3,838,586|1,000,000|0|4,158,845–19,061,483|
|2019-07-08|600000|False|full|1,197,741|600,000|0|2,297,010–9,268,007|
|2019-07-08|600000|False|minus_trend|1,197,741|600,000|0|2,297,010–9,268,007|
|2019-07-08|600000|False|minus_intel|1,651,367|600,000|0|2,552,134–14,037,094|
|2019-07-08|600000|False|minus_auditor|1,402,606|600,000|0|2,511,829–10,197,707|
|2019-07-08|1000000|False|full|4,303,876|992,000|0|3,792,497–17,019,878|
|2019-07-08|1000000|False|minus_trend|4,303,876|992,000|0|3,792,497–17,019,878|
|2019-07-08|1000000|False|minus_intel|4,303,876|992,000|0|4,065,513–22,053,268|
|2019-07-08|1000000|False|minus_auditor|3,291,051|992,000|0|4,017,779–18,664,250|
|2019-06-10|600000|True|full|1,963,885|600,000|0|—|
|2019-06-10|600000|True|minus_auditor|2,109,028|600,000|0|—|
|2019-06-10|1000000|True|full|1,841,959|1,000,000|300,000|—|
|2019-06-10|1000000|True|minus_auditor|2,230,396|992,000|300,000|—|
|2019-06-17|600000|True|full|1,568,839|596,000|40,000|—|
|2019-06-17|600000|True|minus_auditor|1,546,567|600,000|120,000|—|
|2019-06-17|1000000|True|full|3,188,165|1,000,000|40,000|—|
|2019-06-17|1000000|True|minus_auditor|3,121,858|1,000,000|184,000|—|
|2019-06-24|600000|True|full|2,281,011|596,000|120,000|—|
|2019-06-24|600000|True|minus_auditor|2,256,059|596,000|120,000|—|
|2019-06-24|1000000|True|full|3,439,123|1,000,000|120,000|—|
|2019-06-24|1000000|True|minus_auditor|4,263,081|1,000,000|120,000|—|
|2019-07-01|600000|True|full|1,876,829|596,000|0|—|
|2019-07-01|600000|True|minus_auditor|1,964,325|600,000|0|—|
|2019-07-01|1000000|True|full|10,353,650|1,000,000|0|—|
|2019-07-01|1000000|True|minus_auditor|10,146,299|1,000,000|0|—|
|2019-07-08|600000|True|full|1,106,819|596,000|24,000|—|
|2019-07-08|600000|True|minus_auditor|1,301,517|592,000|72,000|—|
|2019-07-08|1000000|True|full|4,258,745|1,000,000|24,000|—|
|2019-07-08|1000000|True|minus_auditor|3,179,795|1,000,000|60,000|—|
