# Stage 1
YouNiverse, Zenodo 4650046. CC BY 4.0 metadata. Views are cumulative crawl snapshots. Mentor Q&A is unavailable. The 2019-09-29 anchor and seven-day lag are assumptions for the 29 Oct to 23 Nov 2019 crawl. Training through June 9, tuning June 10 through August 4, 2019. Final period begins August 5. Later subscribers for pricing and follower baseline only.
AI assistance: OpenAI Codex (GPT-6.2-sol), attachment review and implementation. PyMuPDF for document reading. Python 3.11 standard library, curl, Windows PowerShell. Starter uses pandas. No fitted model in Stage 1.
Stage 1 export and measurement dependencies pyarrow 18.1.0 and psutil 6.1.1. SQLite via sqlite3. Python modules csv, gzip, json, random, sys, re, datetime, collections, pathlib, hashlib, subprocess, shutil, time, math, tempfile, unittest, urllib, itertools. pip for installation.
Stage 2 uses the Stage 1 YouNiverse cohort, Python 3.11 standard library (including random, hashlib, collections, csv, json, pathlib, unittest and datetime), PyArrow and psutil via storage.py, Git and OpenAI Codex. No model fitted.
Expanded ingestion uses Python 3.11 standard library msvcrt for Windows locking, gzip for uncompressed positions, SQLite WAL, PyArrow, psutil, PowerShell Start-Process and Git. Existing YouNiverse metadata and channel reference only. OpenAI Codex assisted with implementation and tests.
Source licence verified against Zenodo record 4650046 (CC BY 4.0). Structural verification and usual baseline use Python standard library decimal, statistics, re, gzip, sqlite3, json, datetime, collections, subprocess and csv, psutil, PyArrow. Codex assisted with implementation. No fitted model.
View recovery uses Python 3.11 decimal, json, sqlite3, gzip, pathlib, unittest and tempfile. Tests use a synthetic gzip file and two in-memory databases. Codex assisted with changes.
Stage 3 uses Python 3.11 (collections, random, math, statistics, itertools, json, datetime, unittest, csv, re, bisect, pathlib), PyArrow and the existing filtered YouNiverse export. OpenAI Codex assisted with baseline scoring. No external inference service was called.
Stage 3 history reconciliation uses frozen YouNiverse development Parquet, read-only structure.sqlite, Python csv, sqlite3, json, datetime, pathlib, collections, PyArrow and Codex assistance. No model fitted.
Stage 3 pre-planner verification uses existing Python unittest, csv, JSON, datetime, re, PyArrow, Git and Codex. Alternative brief dictionaries were hand specified with Codex assistance and require human review.
Stage 4 baseline UI and offline replay use Python 3.11 http.server, time, urllib.request, json, math, re, csv, shutil, datetime, pathlib, collections, statistics and unittest, existing PyArrow 18.1.0 and psutil 6.1.1, HTML/CSS and browser JavaScript, Node.js for syntax validation, Git, PowerShell and Codex coding assistance. No generative runtime, model fitting or inference API. Host model switching unavailable.
Stage 5 | LightGBM 4.6.0 quantile trees, NumPy 1.26.4, SciPy 1.13.1, Matplotlib 3.9.4, PyArrow 18.1.0, psutil 6.1.1. Python 3.11 including re, statistics, calendar, math, random, datetime, csv, json, hashlib, pathlib, os, itertools, gc, sys, collections, unittest and subprocess. Frozen v2 YouNiverse v2 development export only. Codex assisted with code and review. No prompted comparison was called. No external embeddings or price service.
Stage 6 uses the frozen YouNiverse development export and the Stage 5 Python 3.11 environment. NumPy implements standardized Ridge regression with an unpenalized intercept, LightGBM implements regression and quantile trees, PyArrow filters development rows, and the Python standard library handles text cosine similarity, randomness, hashing and CSV. Git, PowerShell and OpenAI Codex supported implementation. No embedding service, prompted model or automatic human-label substitute was used.

Stage 7 uses Python 3.11 standard library HTTP, JSON, hashing, Decimal, regex, threading, CSV and timers; existing NumPy, LightGBM, PyArrow, YouNiverse development exports, HTML/CSS/JavaScript and Codex. Offline fixtures are authored examples. Optional Gemini Developer API gemini-3.1-flash-lite (the published 3.1 Flash-Lite text model), standard paid USD per text input token 0.00000025 and output including thoughts 0.00000150, checked 2026-12-26 at https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite . No paid API call authorized by default.

Stage 8 development package. Python 3.11, GNU Make, Docker tooling (Dockerfile provided), Git and SHA-256. No additional dataset or estimator. Dependencies and fitted artifacts are listed in requirements.txt and config/development.lock.json. Reviewer calibration remains pending. The saved array contains development creator ordinals, target values, dates and predictions with no titles or source creator keys. Seeded bootstrap, 2,000-draw Monte Carlo, matched perturbations and decision thresholds use existing NumPy. No training, external model call or evaluation release in this build. Codex assisted with implementation and review. See the role disclosures below. Team-reported live Gemini check belongs to Stage 7. Stage 8 smoke tests use a fake transport with explicit test credentials only. See config/llm.yaml for exact model and price provenance. No claims about unverified team tools.

## Stage 8.1 and release design

The Windows release runner uses the existing pinned packages, CPython 3.11 standard library, Git, a local approval receipt, SHA-256 verification and an exclusive journal. OpenSSH, GPG and a separate host are unnecessary. No additional dataset, trained weights or hosted inference provider. Synthetic tests use fake responses and fictional 2018 posts. PyMuPDF supports the audit report.

## AI assistance and attribution

- **OpenAI Codex** assisted with design, implementation, debugging, automated tests, audits, deployment packaging and documentation. The resolver repair and the base of the Stage 10.5 diagnostic are recorded at `0bf6487a8694b41ab4cffbe757e2085fd3301ecd` on 2026-12-27.
- **GPT-6.2 Sol** appears in the earlier implementation record. The lead requested it for planner, test and UI work. The available records do not verify routing for each task.
- **Astra** performed the pre-release review of 0b30c25 according to the team lead. The exact model ID for that review was not reported.
- **Claude** assisted with the initial technical blueprint and starter script, per Shreyansh's corrected attribution. The specific model and generation date are unknown. The supplied files have local modification dates of 2026-12-25. Their SHA-256 identifiers are `86853f88285ca977ddc00081d3dc6f045d7f675fdeee30067418150174fd2558` for the blueprint PDF and `c1bf56264a88d925b850d385f02a5d6c94211a27a5479cf19b665251dada5fc9` for the original prepare_youniverse.py.
- **GPT-6 Luna** was requested for documentation. Routing was not verified.
- **Google Gemini** uses `gemini-3.1-flash-lite` for optional live brief parsing, edits, explanations and conflict rulings. The separate 200-post comparison remains locked. See config/llm.yaml for model and pricing.

## Stage 8.2 | Verified live smoke result

The team lead supplied this successful Google Gemini API brief validation after the earlier HTTP 200 validation failure. It represents one smoke request, documented on 2026-12-26 in `26137e4839403c5972576ff2fd5ba361157a8dbb`. The request timestamp was not recorded. The Stage 8.2 development checks used cached or synthetic responses.

```json
{"model": "gemini-3.1-flash-lite", "http_status": 200, "input_tokens": 152, "output_tokens": 73, "thoughts": null, "cost_usd": "0.00014750", "validated": true, "ms": 1106.68}
```

The private web package uses Python 3.11 (standard library including http.server, secrets, gzip, shutil, threading, hashlib and pathlib), NumPy 1.26.4, HTML, CSS, JavaScript and the existing development snapshots and response cache. Node.js and Chrome were used for UI checks. The Docker recipe uses python:3.11-slim. No new dataset, learned weights or inference provider.

## Stage 9A development promotion

Codex assisted with the feature implementation, model fitting, evaluation, reproducibility checks and documentation. The input remains the authorized YouNiverse development projection (16.715% prefix coverage). No new data source, external embedding model or live API request was used for promotion.

Python 3.11, LightGBM 4.6.0 (six 28-leaf quantile models), NumPy 1.26.4, SciPy 1.13.1, PyArrow 18.1.0 and scikit-learn 1.5.2 (TF-IDF, truncated SVD and normalized text vectors) support the promoted build. The pinned environment also includes joblib 1.6.0, threadpoolctl 3.8.0 and cloudpickle 3.1.3. The discarded development experiments included rank scoring, logistic regression, a publication-bin change and empirical Bayes shrinkage. The planner uses cached deterministic fixtures for replay.

## Stage 10 development experiment

Codex supported development replays, scenario controls, attribution, reports and Chrome smoke checks. The experiment reuses the existing development projection, frozen LightGBM and TF-IDF/SVD transformations, SciPy, NumPy, PyArrow, Python standard library, Node and local Chrome. The existing Gemini model and prices are read from config/llm.yaml. Offline benchmark receipts describe local execution. Test-provider receipts exist only inside temporary test directories. The private Gemini resolver archive is excluded from source control and from the web package.

## Stage 10.5 | Reviewed Google Gemini API decisions

The team ran `gemini-3.1-flash-lite` on five pseudonymous development candidates for the 2019-06-10 gaming headset brief at ₹6,00,000. The local ledger was last written on 2026-12-27. Individual receipts contain durations only. All five validated on the first attempt. The reviewed batch used 4,161 input and 950 output tokens, 1,063–2,047 ms per call and $0.00246525 total at the configured rates. Earlier attempts are excluded from this batch cost.

The allowlisted [replay file](../src/llm/reviewed_gemini.jsonl) has SHA-256 `a7bc53137715385bb379084c90e816ff849891e8c47191b76cb156003efa0d92`. It contains exact prompts, responses, token totals and selected receipt fields. Keyless replay revalidates citations and incurs zero additional provider cost. The [₹6 lakh diagnostic](../reports/stage10/six_lakh_diagnostic.md) uses the original deterministic review policy. Codex assisted with attribution, replay validation, diagnostics and tests using Python 3.11, pytest 8.4.2, Node.js and the existing development dependencies.
