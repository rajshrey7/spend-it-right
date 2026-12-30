# Campaign review

## Stage 18D

Start the local workspace with `python -B -m app.app`. The server verifies the development snapshots plus the two files config/active18.json and config/active18.sha256. Include both in a hosted package. Check /healthz for readiness. The 17D-v2 score is a calibrated alteration probability. The older clean-reference percentile remains descriptive evidence. The exclusion cutoff is 0.81. Offline review applies the 17E avoidance cap. Optional live rulings can differ from that deterministic benchmark.

For local model reproduction, use the verified development projection and 17E caches. Follow the [18A preparation](../reports/stage18/intel.md), then run `python -B -m eval.train18d` and `python -B -m eval.build18d`. The private models stay under work/research18. Compare the generated work/active18.json to config/active18.json and run `python -B -m eval.verify18d`. Rebuilding does not replace reviewed hashes. The web process uses only forecasts and requires no weights.

## Reference snapshots

The web process binds to all interfaces. Use a trusted network and limit inbound access. See the repository README for private deployment packaging.

PROVISIONAL. Source prefix 16.715%. The single 2019-09-29 anchor and seven-day visibility delay are assumptions. Mentor Q&A is unavailable. The 29 October to 23 November 2019 crawl provides cumulative views. Check median log ratios and matched-creator changes in reports/stage5/monthly.csv. July covers its first week only.

Run from the repository root in Windows PowerShell using the existing Python 3.11 environment. The local development snapshot created in this workspace is ignored by Git. To rebuild it you need the verified Stage 5 and Stage 9A work directories, Stage 6 vintage and activity files, the verified v2 split and processed development exports. Run py -3.11 -m src.planner.prepare followed by py -3.11 -m src.planner.snapshot after restoring those prerequisites.

    py -3.11 -m app.app

Open http://127.0.0.1:8077 in a local browser. Check "Acme gaming headset 6 lakh" on June 10, confirm the proposed inputs, inspect Why, preview "budget 10 lakh", confirm, compare and export. Use one server process. Keep exported receipts private. Restarting clears pending proposals and approval state. The approval receipt is a local file. Activity and view histories never enter the language provider. A live brief or edit will send the typed text. Use pseudonyms.

Default mode reads src/llm/cache.json, with authored development examples and no invented token counts. A cache miss uses local rules. For the optional Google adapter, set LIVE_LLM=1 and provide GEMINI_API_KEY through the process environment. Clear LIVE_LLM to replay. No key is read in cache mode. The standard paid text price is recorded in config/llm.yaml. Actual invoice discounts and free allowances are outside that calculation. Usage is provider-reported, including thinking when present. A missing count means unknown. Local call records under work/stage7_calls.jsonl exclude original prompts and credentials.

## Review evidence

    py -3.11 -m unittest discover -s tests -p test_grounding.py
    py -3.11 -m unittest discover -s tests -p test_stage7.py
    py -3.11 -m eval.replay
    py -3.11 -m app.benchmark

The historical simulator fixes every allocation before loading the development labels. The planner with conflict review disabled is checked against an independent unpruned solver using the promoted forecasts at 99% and lambda 0.10. Historical eligibility uses 30 titles and tags and at least three recent posts. Plan-mode features require ten visible outcomes. The top ten lists use affordable eligible creator pools. The dated LightGBM forecast averages available tag forecasts on the ten most recent prior uploads, neutral zero if unmatched. The clean dev Auditor reference ends one year before July 8. The max percentile is a review signal, not a fraud probability. The workspace uses the evaluated Stage 9A forecasts. Stage 17 candidates run separately. The separate brief annotation task is still pending.

Ledger facts f1 through f6 are creator, distrust, relevance, avoidance, first-slot risk-adjusted views per rupee, and trend. Spend differences are signed. Moved rupees count positive reallocations once per campaign; the unspent change is reported separately. Cache examples cap creators for high distrust or borderline avoidance and keep relevance-only cases. These are authored fixtures for reproducible replay, with no provider provenance. Do not interpret their performance as a live Gemini evaluation. The --fixtures switch deliberately regenerates the cache. Review any change before committing it.

Latency samples cover a warmed loopback HTTP server through JSON receipt, including parsing, confirmation request, solving and serialization. The clock excludes user review time, browser painting, cold-start preparation and live networking. The five 28-day windows overlap. Aggregate views are replay sums with repeated publications possible. The UI carries the same caveats into the approved JSON.

The current UI also requires work/scenarios.json and the hashes in config/snapshots.json. Follow the root README to restore both snapshots. The cost total covers one confirmed plan version and its follow-up questions. It shows unknown if any live charge is unavailable. Cache replay and offline fallback add zero incremental cost.

## Stage 10 development review

For keyless Gemini replay use the development snapshot with its matching signal sidecar, set `LIVE_LLM=0`, choose 2019-06-10 and run the ₹6 lakh gaming headset sample. Why identifies five Gemini receipt replays and the model. The web package includes only the reviewed five-entry subset in `src/llm/reviewed_gemini.jsonl`. Exact prompt matches take precedence over local recordings. Other requests can still use reviewed fixtures or the safe fallback.

Use the verified Stage 9A private bundle. Run `py -3.11 -B -m eval.visibility` then `py -3.11 -B -m eval.scenario_report` from the repository root for the tuning tables. The first command projects the reference Auditor's strongest signal labels to work/agent_signals.json for this development snapshot. Generated packages can include this small pseudonymous sidecar. Without it the room displays Signal unavailable. Keep the sidecar with its originating bundle.

Start with `py -3.11 -B -m app.app`. On Compare, choose a scenario or enter “reduce budget to 6 lakh, exclude the riskiest creator, and limit everyone to 2 posts”. The request uses distrust among currently selected creators, resolving ties by pseudonym. Confirm the preview to solve. Undo and Restore replay the saved constraints and resolver decisions through the solver. The version history and JSON receipt cover the current browser workflow. The server retains up to 256 plan handles. Approval and a new brief start separate receipts.

The local recorder allows twelve seconds for each resolver attempt and one retry per candidate. Five candidates can cause up to ten billable requests. A transport retry keeps the original key. Validation retries derive a separate key from the same evidence and a fixed correction hint. Replay verifies the precise recorded request and validates the decision again. The recorder prints each attempt and counts only successful live decisions. Validation messages contain fixed diagnostic codes. A full JSON fence is accepted. Extra prose outside the JSON fails validation. Interactive calls share the request deadline, including a smaller allowance on edits to leave time for the solver.

Run `py -3.11 -B -m app.record_resolver` on an authorized development machine with LIVE_LLM=1 and GEMINI_API_KEY set in the environment to collect the June 10 development resolver decisions. This sends pseudonymous facts to Gemini and can incur provider charges. The parser uses the offline sample for this command. Successful validated provider responses go to work/gemini_resolver.jsonl, including the exact prompt, reply, usage, latency and USD receipt. With LIVE_LLM=0 the UI checks the semantic request key and validates the response again before replay. Legacy fixtures remain labelled separately. For reproducibility keep the private ledger outside the repository. Never commit keys, raw receipts or original titles.

The Compare header and allocation table compare consecutive versions. The full metrics table compares the original to the revised version. CPM divides rupees spent by thousands of expected views. Risk exposure averages distrust percentiles by spend. A high percentile describes an unusual pattern, without establishing that a creator acted improperly.
