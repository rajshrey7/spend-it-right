# Stage 10 review

Base cb0cdbb, development projection only, 16.715% prefix. The seven-day replay matches Stage 9A full totals for both budgets and reproduces the two frozen Intel MAEs to 1e-7. The YouNiverse seven-day lag and 2019-09-29 anchor remain assumptions. The five four-week windows overlap. Date omissions measure sensitivity to individual origins.

## What changed with visibility

The ₹10 lakh full plan wins against both comparators for every lag and every individual omission. At ₹6 lakh, omitting June 17 leaves just 27,355 views of advantage at seven days. Under 14 days, the full plan trails the official planner in four of five omissions. Under 21 days, removing June 24 reverses the observed gain. Pre-existing training choices still encode seven-day assumptions. Only development inference visibility changes.

## Verification

The dev runner passed 93 ordinary checks and three integration checks with opaque sentinel positions. The new cases cover compound preview and confirmation, CPM and zero-denominator handling, restoration through the solver, resolver field mappings, unsupported evidence, ungrounded digits, fallback and synthetic replay. Chrome exercised six screens, an edit, risk comparison, undo, restore, the post cap and approved receipt download. A follow-up JavaScript syntax check passed. HTTP timings cover preview plus solve on a warmed development host.

|Mode|Request|Median seconds|p95 seconds|Slowest seconds|Breaches|
|---|---|---:|---:|---:|---:|
|Cache|Brief|1.808|2.352|2.529|0/10|
|Cache|Edit|1.750|2.279|2.295|0/10|
|Offline|Brief|1.916|2.844|2.864|0/10|
|Offline|Edit|1.815|2.740|2.761|0/10|

Live Gemini collection is pending an environment credential. The provider test used a temporary synthetic receipt. Historical review fixtures carry their own source label. Live latency and billing remain unverified for the new prompt.

## Reproduction

See app/README.md for the private projection, semantic receipt workflow and scenario controls. Run `python -B -m eval.dev_tests` on the authorized development host. For latency run `python -B -c "import eval.replay as r; from pathlib import Path; r.folder=Path('work'); from app.benchmark import run; run()"` with LIVE_LLM=0. Reported timings are local and exclude time spent by a reviewer deciding whether to confirm.
