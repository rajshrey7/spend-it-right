# Tuning replay | PROVISIONAL

PROVISIONAL · YouNiverse snapshot assumption: 2019-09-29 anchor, seven-day lag. Mentor Q&A unavailable. Crawl 29 Oct–23 Nov 2019. Prefix coverage 16.715%. Monthly drift check: median log ratio −0.0562 in June vs −0.0350 in July 1–7 (partial month). Historical associations only. Brief fit is rule-based; human labels pending.

Fixed 99th percentile, penalty 0.10, same deterministic fixture policy on all arms: restrict high distrust or borderline avoidance to one slot and retain relevance-only cases. Seeds 42 through 46. Altered histories are drawn once per date before budget eligibility, rounded to nearest creator. Three spikes, three deletions and four title swaps per complete ten, cycling through the remaining positions. Eligibility, first-slot scores, publication activity, brief match, creator topic mix and distrust are recomputed. The global dated forecast and clean historical reference stay locked. Any altered purchase earns zero. The 28-day windows overlap by 21 days.

Positive difference favors full. Paired 95% percentile intervals resample five entire dates with replacement 1,000 times and compare summed views. Because windows overlap and the sample is small these intervals describe replay variability only. Missing slots and altered purchases earn zero. Coverage is descriptive across five plans; repeated views are possible. The usual-result estimate uses its own historical interval with a training-only lower quantile. For the simulated usual range the empirical Intel errors are replaced by the baseline log outcomes.

|Stress|INR|Variant|Views|Full less variant [95%]|Altered INR|Clean restrictions|Missing / slots|Inside|Mean width|
|---|---:|---|---:|---|---:|---:|---|---|---:|
|False|600000|full|10,896,451|+0 [0, 0]|0|23|4/63|2/5|10,060,333|
|False|600000|minus_trend|10,896,451|+0 [0, 0]|0|10|4/63|2/5|10,060,333|
|False|600000|minus_intel|12,924,566|-2,028,115 [-5,595,834, 743,638]|0|20|5/63|2/5|14,662,243|
|False|600000|minus_auditor|9,510,992|+1,385,459 [-202,822, 3,435,982]|0|4|5/63|1/5|10,978,842|
|False|1000000|full|29,940,481|+0 [0, 0]|0|21|2/47|3/5|18,022,118|
|False|1000000|minus_trend|29,940,481|+0 [0, 0]|0|10|2/47|3/5|18,022,118|
|False|1000000|minus_intel|18,006,578|+11,933,903 [-102,504, 24,423,847]|0|19|2/56|1/5|22,132,450|
|False|1000000|minus_auditor|30,834,573|-894,092 [-1,595,629, -326,193]|0|3|1/51|3/5|18,614,855|
|True|600000|full|8,874,415|+0 [0, 0]|104,000|17|5/65|—|—|
|True|600000|minus_auditor|9,263,126|-388,711 [-1,215,019, 301,699]|156,000|1|7/67|—|—|
|True|1000000|full|23,360,877|+0 [0, 0]|364,000|14|1/53|—|—|
|True|1000000|minus_auditor|23,188,304|+172,573 [-1,067,350, 1,126,605]|480,000|0|6/57|—|—|

|Date|Budget|Stress|Variant|Views|Spend|Altered spend|10th–90th|
|---|---:|---|---|---:|---:|---:|---|
|2019-06-10|600000|False|full|1,978,987|600,000|0|2,667,727–18,136,459|
|2019-06-10|600000|False|minus_trend|1,978,987|600,000|0|2,667,727–18,136,459|
|2019-06-10|600000|False|minus_intel|3,796,206|596,000|0|3,407,646–22,929,002|
|2019-06-10|600000|False|minus_auditor|1,860,123|600,000|0|3,134,006–20,209,692|
|2019-06-10|1000000|False|full|3,018,022|992,000|0|3,912,108–27,631,189|
|2019-06-10|1000000|False|minus_trend|3,018,022|992,000|0|3,912,108–27,631,189|
|2019-06-10|1000000|False|minus_intel|3,051,006|1,000,000|0|4,954,784–33,100,995|
|2019-06-10|1000000|False|minus_auditor|3,454,545|992,000|0|4,584,352–30,008,018|
|2019-06-17|600000|False|full|2,954,018|596,000|0|2,753,063–17,438,273|
|2019-06-17|600000|False|minus_trend|2,954,018|596,000|0|2,753,063–17,438,273|
|2019-06-17|600000|False|minus_intel|3,536,733|596,000|0|3,303,059–20,839,556|
|2019-06-17|600000|False|minus_auditor|1,888,127|600,000|0|3,004,974–18,352,916|
|2019-06-17|1000000|False|full|2,998,287|1,000,000|0|3,986,677–25,029,988|
|2019-06-17|1000000|False|minus_trend|2,998,287|1,000,000|0|3,986,677–25,029,988|
|2019-06-17|1000000|False|minus_intel|3,263,697|1,000,000|0|4,788,445–33,023,857|
|2019-06-17|1000000|False|minus_auditor|3,107,361|1,000,000|0|4,268,453–26,066,070|
|2019-06-24|600000|False|full|2,564,746|596,000|0|2,076,894–9,066,737|
|2019-06-24|600000|False|minus_trend|2,564,746|596,000|0|2,076,894–9,066,737|
|2019-06-24|600000|False|minus_intel|2,126,208|600,000|0|2,826,397–15,296,741|
|2019-06-24|600000|False|minus_auditor|2,754,895|596,000|0|2,109,965–9,588,656|
|2019-06-24|1000000|False|full|4,193,596|1,000,000|0|3,178,340–18,878,152|
|2019-06-24|1000000|False|minus_trend|4,193,596|1,000,000|0|3,178,340–18,878,152|
|2019-06-24|1000000|False|minus_intel|3,699,312|1,000,000|0|4,099,837–21,742,489|
|2019-06-24|1000000|False|minus_auditor|4,193,596|1,000,000|0|3,178,340–18,878,152|
|2019-07-01|600000|False|full|1,747,333|596,000|0|2,267,444–9,225,916|
|2019-07-01|600000|False|minus_trend|1,747,333|596,000|0|2,267,444–9,225,916|
|2019-07-01|600000|False|minus_intel|1,814,052|596,000|0|2,655,140–14,953,200|
|2019-07-01|600000|False|minus_auditor|1,605,241|600,000|0|2,253,954–9,955,043|
|2019-07-01|1000000|False|full|10,048,096|1,000,000|0|3,072,608–18,002,286|
|2019-07-01|1000000|False|minus_trend|10,048,096|1,000,000|0|3,072,608–18,002,286|
|2019-07-01|1000000|False|minus_intel|3,688,687|992,000|0|4,145,872–22,796,090|
|2019-07-01|1000000|False|minus_auditor|10,219,605|1,000,000|0|3,156,579–17,456,816|
|2019-07-08|600000|False|full|1,651,367|600,000|0|2,216,131–8,415,541|
|2019-07-08|600000|False|minus_trend|1,651,367|600,000|0|2,216,131–8,415,541|
|2019-07-08|600000|False|minus_intel|1,651,367|600,000|0|2,552,134–14,037,094|
|2019-07-08|600000|False|minus_auditor|1,402,606|600,000|0|2,341,482–9,632,282|
|2019-07-08|1000000|False|full|9,682,480|1,000,000|0|3,042,320–17,761,027|
|2019-07-08|1000000|False|minus_trend|9,682,480|1,000,000|0|3,042,320–17,761,027|
|2019-07-08|1000000|False|minus_intel|4,303,876|992,000|0|4,065,513–22,053,268|
|2019-07-08|1000000|False|minus_auditor|9,859,466|1,000,000|0|3,302,751–19,155,693|
|2019-06-10|600000|True|full|1,978,987|600,000|0|—|
|2019-06-10|600000|True|minus_auditor|1,860,123|600,000|0|—|
|2019-06-10|1000000|True|full|1,808,975|992,000|300,000|—|
|2019-06-10|1000000|True|minus_auditor|2,245,498|992,000|300,000|—|
|2019-06-17|600000|True|full|1,568,839|596,000|40,000|—|
|2019-06-17|600000|True|minus_auditor|1,546,567|600,000|120,000|—|
|2019-06-17|1000000|True|full|3,085,591|1,000,000|40,000|—|
|2019-06-17|1000000|True|minus_auditor|2,765,801|1,000,000|120,000|—|
|2019-06-24|600000|True|full|2,363,798|596,000|40,000|—|
|2019-06-24|600000|True|minus_auditor|2,754,895|596,000|0|—|
|2019-06-24|1000000|True|full|4,193,596|1,000,000|0|—|
|2019-06-24|1000000|True|minus_auditor|4,193,596|1,000,000|0|—|
|2019-07-01|600000|True|full|1,718,362|596,000|0|—|
|2019-07-01|600000|True|minus_auditor|1,698,935|596,000|0|—|
|2019-07-01|1000000|True|full|10,142,951|1,000,000|0|—|
|2019-07-01|1000000|True|minus_auditor|9,975,716|1,000,000|0|—|
|2019-07-08|600000|True|full|1,244,429|596,000|24,000|—|
|2019-07-08|600000|True|minus_auditor|1,402,606|596,000|36,000|—|
|2019-07-08|1000000|True|full|4,129,764|1,000,000|24,000|—|
|2019-07-08|1000000|True|minus_auditor|4,007,693|1,000,000|60,000|—|
