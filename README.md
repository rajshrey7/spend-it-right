# Spend It Right

**Team Nirvana** · Shreyansh Raj (Team Leader), Ashish Kumar and Sourav Poddar

[Open the public Render Singapore prototype](https://spend-it-right-rajshrey7.onrender.com/) · [Six-page report](reports/final/Spend_It_Right_Final_Report.pdf) · [Presentation](reports/final/Spend_It_Right_Presentation.pdf) · [Submission guide](reports/final/LINKS_AND_ACCESS.txt)

No login is required. After [15 minutes without traffic](https://render.com/docs/free), the free service may take about 25 seconds or longer to wake. Allow a minute before refreshing. The app uses development snapshots. Past posts suggest but do not prove future results.

Local campaign planner and reproducible development replay. **PROVISIONAL**. A 16.715% file prefix, different exposure times, lagged snapshot assumptions and overlapping campaign windows limit interpretation. See [DATA_NOTE](DATA_NOTE.md), [decisions](DECISIONS.md), [architecture](ARCHITECTURE.md) and [declarations](DECLARATIONS.md).

## Frozen final results

The one-time `FINAL=1` evaluation used [commit b4a17b9](https://github.com/rajshrey7/spend-it-right/commit/b4a17b966a307f4e419dd80eddab8db2b45d5f0e). Review the [final scorecard](reports/final/final_results_summary.md) for post errors, paired intervals, date-level spending totals, comparisons and limitations. The [200 sanitized Gemini responses](reports/final/gemini_200_responses.jsonl) provide the published sample evidence. These exports support inspection of the reported results. Private evaluation inputs and journals stay off GitHub. Do not repeat the final test.

The first Gemini call timed out after 60.344 seconds. A separate recovery kept the locked sample and made 222 attempts for 200 valid replies. Recorded replies cost $0.010247. Failed-call usage is unknown. Organizer acceptance of the recovery is unconfirmed.

## Stage 9A development results

See the [paired Intel metrics](reports/stage9/intel.json), [campaign comparison](reports/stage9/campaign.json) and [ablation tables](reports/stage8/summary.md). Stage 5 remains the archived reference at adac5e0. The current app uses the refreshed private Plan snapshot. The exploratory portfolio range covered 5 of 10 tuning plans. Budget gains are uncertain across the five overlapping windows.

For an authorized refit only, use a separate checkout with the verified development projection and Stage 5 files from the private lock, leaving work/stage9 absent. After installing the pinned environment run `python -m src.intel.promote` then `python -m src.intel.rehearse`. These commands fit the weights and text transform and complete the three-post correction. Keep those outputs private and separate from the reviewed build. Routine replay uses the already fitted bundle. To reconstruct the historical comparison with `python -m eval.promotion`, also supply the original ablation.json and scenarios.json under work/archived-adac5e0.

## First run

Use a fresh Git checkout honoring .gitattributes with original bytes, CPython 3.11 x64, and a virtual environment. Run at the repository root. On Windows use the Python launcher through PowerShell. On Linux use python3.11 in place of py -3.11. GNU Make defaults to python on PATH. Install OpenMP (libgomp1 on Debian).

    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m eval.reproduce --fast

**Public development reproduction.** The last command equals `make reproduce-fast` or `py -3.11 -m eval.reproduce --fast` with the dependencies installed for that interpreter. It checks 33 public files and four prediction inputs, then rebuilds the [tuning tables](reports/stage8/summary.md), [bootstrap intervals](reports/stage8/bootstrap.json) and [plot](reports/stage8/replay.png). It needs no private files, provider key, model fitting or final-period data.

Check for 14,684 paired tuning predictions from 1,036 creators. Caption MAE is 0.74937, Plan MAE is 0.76270 and always-zero MAE is 0.78020. Across five overlapping tuning dates, the clean full planner totals 10,896,451 views at ₹6 lakh and 29,940,481 at ₹10 lakh. The exploratory portfolio range covered 2/5 and 3/5 plans respectively. The human brief review remains pending. Both reproduction commands cover development only.

| GNU Make | Activated Python 3.11 equivalent | Requirements |
|---|---|---|
| make reproduce | python -m eval.reproduce | Approved private development bundle |
| make test | python -m eval.dev_tests | Full development prerequisites and prepared work folder |
| make app | python -m app.app | Prepared snapshots |
| make smoke-live | py -3.11 -m src.llm.smoke_live | Opt-in environment and API authorization |

## Full frozen build

Use the projection-based commands below for development. Historical mixed-cohort readers are disabled in the checkout and in release mode. Only a separate, explicitly authorized archival workspace outside the checkout may opt in with `ARCHIVAL_REBUILD=1`. Leave this variable unset for development, testing and deployment. Split tests use a temporary fixture with opaque stand-ins.

Use a separate, authorized **development-only** directory. Copy exactly the private section of config/development.lock.json preserving relative paths into work/. The private dependency is large. Ask the team lead for the reviewed projection and the matched work files. The development projection contains the 1,350 allowlisted channels and pre-cutoff posts. It is generated on the authorized preparation host only. The signed-off model, residual and prediction directory work/stage5/verified, the promoted work/stage9 directory and the historical Ridge coefficients must come from the original build. Do not mount the source archive, final runner, unseen CSV, credentials or outcome vault. Keep at least 8 GB free RAM and 4 GB disk available. A missing bundle fails closed. Git alone supports fast reproduction. Neither target replaces a fit or downloads raw history.

Full replay starts at the authorized filtered prefix and saved fits. It verifies checksums, scores historical Intel, reconstructs weekly posts and activity, scores both locked trend models, rebuilds as-of UI pools and residual groups, checks all ten campaigns against the stored reference, runs the development Auditor and 60 allocations, then rebuilds fast outputs. Original pre-split extraction and training remain archived and outside this command. Only Stage 7 snapshot replay may use the committed cache. The matched ablation fixes the reviewed policy across every arm. Reproduction forces offline operation regardless of ambient secrets. Run tests after full reproduction. An isolated replay fixture uses the 1,350 development histories and opaque empty stand-ins to exercise all split and allocation checks with the production holdout inaccessible. The original split verifier and config hashes remain in force; fixture hashes live only in a temporary directory.

## Campaign Decision Workspace

Open the [public workspace](https://spend-it-right-rajshrey7.onrender.com/) or start `python -m app.app` in the prepared development checkout and open [the local workspace](http://127.0.0.1:8077). Both use the same development snapshots.

1. **Brief and Check.** Choose June 10, 2019 and enter “Acme gaming headset 6 lakh” to replay the reviewed example. Check lists the interpreted requirements. If a narrow gaming or technology brief qualifies too few creators, Check shows any parent keywords added and the before/after counts before you confirm.
2. **Plan.** Inspect spend and view ranges on the interactive chart. Select a creator to open the intelligence drawer. The exploratory 2,000-draw portfolio range covered **5/10** overlapping Stage 9A tuning plans. Slots share a creator publication draw and residuals use only outcomes visible before the plan date.
3. **Why.** Open C1288 and simulate ignoring its ruling. The workspace compares the allocation with and without that ruling, holding the others fixed. In the reviewed example the cap reduces three slots to one and reallocates ₹1,20,000 across the plan. This interactive override uses a computed counterfactual. It does not call Gemini again or change the approved plan. The three flip points explain what would bring rejected candidates into the plan.
4. **Compare and Approve.** Start a ₹10 lakh scenario, then try “Limit everyone to 2 posts and cut budget to 6 lakh.” Preview both changes, solve, compare the allocations and try Undo or Restore. Approve the chosen version to download a JSON receipt or printable HTML report.

### Live Gemini and offline review

With `LIVE_LLM=1` and an environment key, `gemini-3.1-flash-lite` interprets new briefs, answers questions such as “Could you tell me why C0275 missed the cut?”, parses edits and resolves agent disagreements. Generated explanations must use `{{fN}}` placeholders for plan facts. The validator rejects raw digits, currency symbols, percent signs and unknown IDs. Resolver citations must match the explanation exactly. Code renders the values.

**5/5 recorded Gemini conflict rulings** validated and replayed offline for the June 10 example. New campaigns can mix live decisions, validated replay and deterministic fallback. Missing credentials, timeouts or exhausted spend limits trigger cache or offline handling. Invalid rulings fall back to a one-post cap. Check the call log for the actual mode. See [deployment settings](#deploy-to-render--hf-spaces) for the spending limits.

**Submission verification.** In an isolated Windows development copy, `py -3.11 -m pytest` passed **132/132** tests with 13 dependency warnings. Split tests use opaque stand-ins and release tests use synthetic fixtures. In a separate public checkout, the fast command reproduced the saved tuning summary and bootstrap results exactly.

For blind review return two independent copies of reports/stage6/brief_titles.csv, preserving the row order, original fields and Unicode. Append gaming_headset and violence_adult, each 0 or 1. Supply a third aligned file resolving disagreements if necessary. Run python -m eval.validation.brief_review work/a.csv work/b.csv work/adjudicated.csv. Until human review the brief is rule-based. Never commit reviewer returns or personal credentials.

## Deploy to Render / HF Spaces

From the prepared Windows checkout, run `py -3.11 -m app.package`. It verifies the two precomputed development snapshots and prints a private build folder and ZIP under work/. Use **only the generated folder contents** as the deployment root. Keep it private because the development snapshot contains historical text. The repository Dockerfile is for reproduction. The generated Dockerfile uses only the web app, its configuration, cache, NumPy and gzip snapshots. No archive, Parquet, model weights, release code or keys are needed.

For a public deployment, use the default package and serve it over HTTPS. The separate `--reviewer` option builds a restricted version for private review. Judges can use the existing public link directly.

Live mode can send brief and edit text, questions and relevant plan facts to Gemini. Use only approved inputs. Reviewed responses replay without a new charge. By default the app reserves up to USD 0.01 per original brief including its edits, restores and questions, and USD 0.10 across the whole server process. Configure `LLM_PLAN_USD` and `LLM_SESSION_USD` to change these limits. The counters reset on restart. Use provider quotas for a persistent limit. A timeout with no usage receipt keeps the reservation and reports unknown cost. See `work/stage7_calls.jsonl` for request hashes, timings and token usage.

- **[Render](https://render.com/docs/docker)** — connect the generated default folder in a private repository to a Docker web service. Use the generated Dockerfile with `python -m app.app`. For live Gemini, set `LIVE_LLM=1` and store `GEMINI_API_KEY` in Render's environment settings. Check that `/` opens the brief screen in a fresh browser session. The hosted Singapore demo also provides `/healthz` through its deployment wrapper.
- **[Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-sdks-docker)** — upload the folder contents to a private Docker Space. Keep the supplied README metadata and Dockerfile. Use the same image command with `PORT=7860` and `app_port: 7860`. Test the built image locally with `docker run --rm -p 7860:7860 spend-studio`.
- **Runtime** — bind to `0.0.0.0:$PORT`. The local app defaults to 8077. Use one process and one replica because previews, approvals and spend counters live in memory. Keep `work/` writable. Leave live mode disabled for offline review. An absent or blank key chooses cache replay, then local rules on misses. Never set FINAL in this service.

## Optional provider check

The default path replays authored cached fixtures, falling back to deterministic rules on misses. The separate smoke command makes one paid synthetic extraction only after explicit opt-in. Supply GEMINI_API_KEY from your secret store and set LIVE_LLM=1 in the process environment. Run py -3.11 -m src.llm.smoke_live. It reports model, status, counts, milliseconds and charge. A failed or incomplete call returns nonzero. Clear LIVE_LLM after the check. The key is sent in an HTTPS header and must never appear in shell history, the image, a recording or an export. Live brief text leaves the machine. Do not use live mode for the frozen development comparisons.

## Independent clean-machine check

Build with docker build -t campaign-dev . then docker run --rm --network none campaign-dev. The build runs the offline fast path. For a complete replay, populate a new writable work mount from the private lock only and run docker run --rm --network none -v "$PWD/work:/campaign/work" campaign-dev make reproduce from that isolated copy. Follow with make test using the same mount. Check 14,684 paired tuning examples, five origins, 60 scored rows, ten frozen baseline matches, and no hash drift. Compare numerical intervals to 1e-9 relative tolerance. Plot pixels may vary by font. For Windows use the native Python commands above. The UI listens on `0.0.0.0:$PORT`, defaulting to port 8077 locally. Open `http://127.0.0.1:8077` on the host and limit network access to trusted reviewers. Use the private deployment bundle for cloud hosting.

No build target releases the final window. The [Day 12 controls](DAY12.md) document the completed run. Preserve the existing freeze tag.

## Release evidence for review

- [Ablation and scoring table](reports/stage8/summary.md) and [predicted vs observed intervals](reports/stage8/ablation.json). Intervals describe model assumptions and can miss entire campaigns. Retain the publication lag when comparing historical simulations.
- [Development SHA-256 lock](config/development.lock.json), [Topic re-score](reports/stage8/forecasts.json), [bootstrap evidence](reports/stage8/bootstrap.json), and [pending label status](reports/stage8/brief_status.json).
- [Human gate](DAY12.md) and [synthetic tests](tests/test_release.py). The human-only comparative release is locked. Do not mount private labels or issue paid sample requests in development.

## Archived Stage 8 verification record

The Python 3.11 development run finished in 716.485 seconds with the private 27-file bundle. Rebuilding the UI and scoring used previously fitted artifacts. All 26 Stage 5 hashes matched. The initial full report rerun differed only in caveat text; all numeric fields and allocations matched after parsing. The fast verification ran again against an isolated projection of 144 Git-index files with dependencies provided by the host and verified 14,684 paired rows in 4.297 seconds. This exercised the offline code outside the private work tree. Docker and GNU Make were unavailable on this Windows host, so the Docker image and Make dispatch remain external checks.

Run python -m eval.dev_tests from the prepared development checkout. The harness tests the split with inert stand-ins and checks the native receipt gate and synthetic comparison without touching the sealed roster. Run python -m eval.jump for the corrected development Auditor comparison. The [rolling jump report](reports/stage8/rolling_jump.json) retains the historical 2.22 benchmark. PROVISIONAL results are 5.80 versus 2.12 over the same 100 development draws, below the target of 6.

## Archived Stage 8.1 review

The UI checks the development lock and canonical hashes in config/snapshots.json. Restore the matching reviewed inputs and rebuild with python -m src.planner.prepare followed by python -m src.planner.snapshot. Do not regenerate hashes to bypass a mismatch. Creator low and high scenarios use publication-weighted conditional q10 and q90. The expected value may exceed q90 in a heavy-tailed distribution. The 2,000-draw portfolio simulation remains exploratory. Three of ten tuning campaigns were covered. Among selected purchase observations, 92 of 115 published posts fell below their conditional median. Dates overlap.

The [Windows checklist](DAY12.md) supersedes the historical Linux workflow. The release path covers the complete experiment. Synthetic tests do not validate actual billing, release permissions or final accuracy. The Day 12 tag requires separate human approval.
