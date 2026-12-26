# Campaign review

The web process binds to all interfaces. Use a trusted network and limit inbound access. See the repository README for private deployment packaging.

PROVISIONAL. Source prefix 16.715%. The single 2019-09-29 anchor and seven-day visibility delay are assumptions. Mentor Q&A is unavailable. The 29 October to 23 November 2019 crawl provides cumulative views. Check median log ratios and matched-creator changes in reports/stage5/monthly.csv. July covers its first week only.

Run from the repository root in Windows PowerShell using the existing Python 3.11 environment. The local development snapshot created in this workspace is ignored by Git. To rebuild it you need the verified Stage 5 and Stage 9A work directories, Stage 6 vintage and activity files, the frozen split and processed development exports. Run py -3.11 -m src.planner.prepare followed by py -3.11 -m src.planner.snapshot after restoring those prerequisites.

    py -3.11 -m app.app

Open http://127.0.0.1:8077 in a local browser. Check "Acme gaming headset 6 lakh" on June 10, confirm the proposed inputs, inspect Why, preview "budget 10 lakh", confirm, compare and export. Use one server process. Keep exported receipts private. Restarting clears pending proposals and approval state. The approval receipt is a local file. Activity and view histories never enter the language provider. A live brief or edit will send the typed text. Use pseudonyms.

Default mode reads src/llm/cache.json, with authored development examples and no invented token counts. A cache miss uses local rules, including a one-post maximum for uncertain conflicts. For the optional Google adapter, set LIVE_LLM=1 and provide GEMINI_API_KEY through the process environment. Clear LIVE_LLM to replay. No key is read in cache mode. The standard paid text price is recorded in config/llm.yaml. Actual invoice discounts and free allowances are outside that calculation. Usage is provider-reported, including thinking when present. A missing count means unknown. Local call records under work/stage7_calls.jsonl exclude original prompts and credentials.

## Review evidence

    py -3.11 -m unittest discover -s tests -p test_grounding.py
    py -3.11 -m unittest discover -s tests -p test_stage7.py
    py -3.11 -m eval.replay
    py -3.11 -m app.benchmark

The historical simulator fixes every allocation before loading the development labels. The planner with conflict review disabled is checked against an independent unpruned solver using the promoted forecasts at 99% and lambda 0.10. Historical eligibility uses 30 titles and tags and at least three recent posts. Plan-mode features require ten visible outcomes. The top ten lists use affordable eligible creator pools. The dated LightGBM forecast averages available tag forecasts on the ten most recent prior uploads, neutral zero if unmatched. The clean dev Auditor reference ends one year before July 8. The max percentile is a review signal, not a fraud probability. Intel remains frozen. The separate brief annotation task is still pending.

Ledger facts f1 through f6 are creator, distrust, relevance, avoidance, first-slot risk-adjusted views per rupee, and trend. Spend differences are signed. Moved rupees count positive reallocations once per campaign; the unspent change is reported separately. Cache examples cap creators for high distrust or borderline avoidance and keep relevance-only cases. These are authored fixtures for reproducible replay, with no provider provenance. Do not interpret their performance as a live Gemini evaluation. The --fixtures switch deliberately regenerates the cache. Review any change before committing it.

Latency samples cover a warmed loopback HTTP server through JSON receipt, including parsing, confirmation request, solving and serialization. The clock excludes user review time, browser painting, cold-start preparation and live networking. The five 28-day windows overlap. Aggregate views are replay sums with repeated publications possible. The UI carries the same caveats into the approved JSON.

The current UI also requires work/scenarios.json and the hashes in config/snapshots.json. Follow the root README to restore both snapshots. The cost total covers one confirmed plan version and its follow-up questions. It shows unknown if any live charge is unavailable. Cache replay and offline fallback add zero incremental cost.
