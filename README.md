<p align="center">
  <a href="https://spend-it-right-rajshrey7.onrender.com/">
    <picture>
      <source media="(max-width: 600px)" srcset="docs/readme/cover-mobile.svg">
      <img src="docs/readme/cover.svg" width="100%" alt="Spend It Right · Team Nirvana · ₹6 lakh allocated across six creators and thirteen posts in the 10 June 2019 demo">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://spend-it-right-rajshrey7.onrender.com/"><strong>Demo ↗</strong></a> ·
  <a href="reports/final/Spend_It_Right_Final_Report.pdf">Report</a> ·
  <a href="reports/final/Spend_It_Right_Presentation.pdf">Slides</a> ·
  <a href="reports/stage17/ensemble.md">Development results</a> ·
  <a href="#quickstart">Quickstart</a>
</p>

**Spend It Right** helps a brand decide which creators to hire and how many posts to buy. Change one decision and see where the money goes, how many views you stand to gain and which risks you take on.

**Stage 17 · In development**

This branch tests [publication probabilities](reports/stage17/weekly_delivery.md), [recurring titles and weekly channel statistics](reports/stage17/channel_history.md) and [forecast ensembles](reports/stage17/ensemble.md). The public demo, slides and historical results describe the earlier build. The new candidates have only been evaluated on development data.

## Your call. One post or three?

You have **₹6 lakh** to launch a gaming headset. Of 349 eligible creators, **C1288** stands out. The planner wants three posts. The Auditor spots a sudden change in the creator’s titles. Gemini recommends one.

**Pick a side to see the trade-off.** Both options use the same budget and the 10 June 2019 development snapshot.

<details>
<summary><strong>Buy one post</strong> &nbsp; · &nbsp; Follow the Auditor’s warning</summary>

The solver frees ₹80,000 from C1288 and ₹40,000 from C0906. Together, that pays for a single ₹1,20,000 post from C0230.

![The cap redirects ₹80,000 from C1288 and ₹40,000 from C0906 to C0230](docs/readme/reallocation.svg)

The resulting plan books **13 posts across six creators**. Its forecast is **64,31,102 views**. The 98.77th percentile tells you how unusual C1288 looked compared with reference creators. It cannot establish fraud.

</details>

<details>
<summary><strong>Buy three posts</strong> &nbsp; · &nbsp; Override the warning</summary>

Hold every other ruling fixed. C1288 gets two posts back, C0906 gets one back and C0230 leaves the plan. The new allocation projects **9,04,066 more views**, with a **0.3433 percentage-point increase** in spend-weighted distrust.

![The decision timeline shows the title shift, Gemini’s cited facts and the exact allocation with the cap removed](docs/readme/why.png)

Simulating the override leaves the approved plan untouched. Replaying the recorded decision makes no new Gemini request.

</details>

## Try it in the workspace

[**Open the Singapore demo ↗**](https://spend-it-right-rajshrey7.onrender.com/) · No login required. After [15 minutes idle](https://render.com/docs/free), the free service can take about 25 seconds or longer to wake. Allow a minute on the first visit.

Choose **10 June 2019** and type `Acme gaming headset 6 lakh`. Confirm the brief, open **Why** and select **C1288** to test your decision.

<a href="https://spend-it-right-rajshrey7.onrender.com/">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/readme/plan-mobile.png">
    <img width="100%" src="docs/readme/plan.png" alt="Spend It Right campaign overview with creator spend, expected views, uncertainty and the C1288 override">
  </picture>
</a>

### Two prompts worth trying

> Could you tell me why C0275 missed the cut?

In the saved ₹6 lakh plan, forcing C0275 in displaced one C0906 post. The plan lost **88,481 risk-adjusted points**. That figure measures the change in the solver’s objective.

> Limit everyone to 2 posts and cut budget to 6 lakh.

Start from the ₹10 lakh version. Preview both changes, solve again and inspect the differences. Undo the edit or approve a version to download its **HTML or JSON receipt**. Approval records your choice without placing an order.

<details>
<summary><strong>See a second comparison</strong> &nbsp; · &nbsp; Same spend, different creators</summary>

Here the buyer kept both budgets at ₹6 lakh. The revised allocation has fewer projected views and a higher cost per thousand views. The right column accounts for each change in spend.

![Comparison of two ₹6 lakh allocations including CPM, exposure, downside and changes in creator spend](docs/readme/compare.png)

</details>

<a id="final-replay"></a>

## Earlier build · historical replay

**Following the biggest creators came last. The simpler planner earned the most views.** It used the same campaign limits with each creator’s usual performance and a baseline range. Spend It Right trailed it by **8.03% at ₹6 lakh** and **4.06% at ₹10 lakh**. Both paired 95% intervals include zero.

[![Final replay totals. At ₹6 lakh, agent-free earned 21.97M views, Spend It Right 20.20M and most-followed 2.48M. At ₹10 lakh, the totals were 26.01M, 24.96M and 8.10M.](docs/readme/views.svg)](reports/final/final_results_summary.md)

*Five 28-day campaigns started weekly from 5 August to 2 September 2019. Overlapping windows can count a post more than once. Unpublished slots earn zero.*

**One date reversed the ₹10 lakh result.** The full system led the simpler planner by 1,306,391 views across the last four dates combined. On 5 August it fell behind by 2,362,137. All five dates count.

**Did the Auditor help?** We altered 20% of eligible creators’ histories in a separate stress test. Posts bought from those creators earned zero. Compared with removing the Auditor, keeping it gained **4,759,015 views at ₹10 lakh** and lost **1,178,519 at ₹6 lakh**. Both intervals include zero.

[Read the date-by-date scorecard](reports/final/final_results_summary.md) · [See the error analysis](reports/final/Spend_It_Right_Final_Report.pdf)

<details>
<summary><strong>Agent scorecard</strong> &nbsp; · &nbsp; 32,108 posts, 1,228 creators, 20 Auditor draws</summary>

| Earlier evaluation | System | Reference |
|:--|--:|--:|
| Caption error · 29,546 posts from seen creators ↓ | **0.75353** | 0.77608 usual result |
| Caption error · 2,562 posts from unseen creators ↓ | **0.78449** | 0.82065 usual result |
| Unseen creators with only three history posts ↓ | 0.99381 | **0.82065** usual result |
| Trend Scout · top-ten hits ↑ | **5.60 / 10** | 0.40 last month · 1.60 random |
| Auditor · planted changes detected ↑ | **5.90 / 10** | 2.05 rolling jump |

Caption error is mean absolute error on `ln((views + 1) / (usual + 1))`. The median of the ten latest visible posts defines “usual”. Predicting zero on this scale means matching that median. Short histories hurt accuracy, and the Auditor fell just short of our 6/10 target.

</details>

> **Two different kinds of uncertainty**
>
> The model’s 80% post intervals covered **80.56%** of seen and **79.00%** of unseen outcomes. The separate 2,000-draw portfolio simulation covered only **5 of 10 tuning plans**. Treat the campaign range as exploratory.

<details>
<summary><strong>Gemini benchmark, costs and timeout recovery</strong></summary>

On the same 100 seen and 100 unseen posts, Caption scored **0.77960 MAE** and `gemini-3.1-flash-lite` scored **0.82596**. The paired 95% interval for Gemini minus Caption was **[−0.03411, +0.11016]**. This comparison is inconclusive.

The original request timed out after 60.344 seconds. A separate recovery on the locked sample took **222 attempts** to obtain 200 valid replies, with 20 timeouts and two HTTP 503 responses. Recorded replies cost **$0.010247**. Failed-call usage is unknown. Organizer acceptance of the recovery is unconfirmed.

The five Gemini decisions in the June demo cost **$0.00246525** to record. Replaying those decisions costs $0. New live requests have their own usage receipts. The final spending comparison used a fixed review policy, so it cannot establish the effect of live Gemini.

[Sanitized baseline responses](reports/final/gemini_200_responses.jsonl) · [Recorded demo rulings](src/llm/reviewed_gemini.jsonl) · [Tool and model declarations](docs/DECLARATIONS.md)

</details>

## How the planner spends a rupee

The models estimate the outcomes. Gemini explains disagreements with citations. An exact solver decides which posts fit the budget.

<details>
<summary><strong>Follow a brief through the code</strong> &nbsp; · &nbsp; Data, agents and solver</summary>

| Step | What happens |
|:--|:--|
| [Temporal Guard](src/guard/) | Builds the history available on the plan date and separates activity from visible outcomes. |
| [Influencer Intel](src/intel/) | Forecasts the range of post outcomes with LightGBM. Caption mode can read a proposed title. Plan mode uses history alone. |
| [Trend Scout](src/trend/) | Ranks 80 topics by expected growth. It guides review priority without multiplying expected views. |
| [Campaign Auditor](src/audit/) | Checks sustained spikes, gaps in posting and changes in title content against a clean reference. |
| [Conflict Resolver](src/llm/) | Recommends keeping, capping or excluding a creator. Every cited number must resolve to a fact in this plan. |
| [Exact planner](src/planner/) | Uses dynamic programming to choose the best feasible combination of slots for the stated objective. |

For each slot, the planner subtracts **10% of the gap between expected and lower views**, then weights the result by the chance that the creator publishes that slot.

```text
slot value = P(publish) × [expected views − 0.10 × (expected views − lower views)]
```

The solver maximizes total slot value within budget. It must book at least **four creators**, use at most **two with 1M+ followers**, buy at most **three posts per creator** and spend at most **35% of budget on any one creator**. All **80/80** saved final allocations passed. The three flip points show what would bring rejected creators into a plan.

</details>

[Architecture](docs/ARCHITECTURE.md) · [Decision log](docs/DECISIONS.md) · [Scoring code](eval/) · [Tests](tests/)

## Quickstart

**For the app**, use the [public workspace](https://spend-it-right-rajshrey7.onrender.com/). **For a local results check**, use the public repository and Python 3.11. No API key, raw archive or model training is needed.

```bash
git clone https://github.com/rajshrey7/spend-it-right.git
cd spend-it-right
```

Use a fresh 64-bit checkout that honors [the repository’s line endings](.gitattributes). On Windows, run these commands in PowerShell.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m eval.reproduce --fast
```

On Linux, install OpenMP (`libgomp1` on Debian), use `python3.11 -m venv .venv` and activate with `source .venv/bin/activate`. The last two commands are the same.

### What you can reproduce

| Goal | Command or evidence | Access |
|:--|:--|:--|
| Rebuild development tables, intervals and plot | `make reproduce-fast` or `python -m eval.reproduce --fast` | Public checkout |
| Replay development from saved fits | `make reproduce` or `python -m eval.reproduce` | Approved private bundle |
| Run the local app | `make app` or `python -m app.app` | Prepared development snapshots |
| Test the development build | `make test` or `python -m eval.dev_tests` | Prepared development checkout |
| Inspect the earlier evaluation | [Scorecard](reports/final/final_results_summary.md) and [200 sanitized replies](reports/final/gemini_200_responses.jsonl) | Public, saved evidence only |
| Compare Stage 17C candidates | `python -B -m eval.ensemble17` | [Prepared research checkout](reports/stage17/ensemble.md) |

The fast command verifies 33 public files and four prediction inputs. Look for **14,684 paired tuning predictions** across 1,036 creators. The [bootstrap results](reports/stage8/bootstrap.json) should show Caption MAE **0.74937**, Plan MAE **0.76270** and always-zero MAE **0.78020**. The [tuning tables](reports/stage8/summary.md) should show 10,896,451 and 29,940,481 views at ₹6 lakh and ₹10 lakh. [View the replay plot](reports/stage8/replay.png).

**Development checks.** Run `python -B -m pytest tests app/app.py` in the prepared Windows checkout. The public reproduction command checks the earlier development snapshot. Keep private inputs, local caches and journals off GitHub.

## Data and limitations

**PROVISIONAL · Past posts suggest but do not prove future results.**

We used a YouNiverse file prefix covering **16.715% of channels**. Gaming and technology dominate this cohort. Of 1,500 selected creators, 1,350 were available for development and 150 were held out. Only 120 held-out creators had eligible final posts.

The actual crawl ran **29 October–23 November 2019**. The replay assumes a single 29 September anchor and seven days before views become visible. Exposure times vary, and the [monthly drift check](reports/stage5/drift.png) cannot remove that uncertainty. Brief matching remains rule-based pending independent human labels.

[Data note](docs/DATA_NOTE.md) · [Download utility](src/ingest/download.py) · [Human review status](reports/stage8/brief_status.json) · [Development metrics](reports/stage9/intel.json) · [Campaign comparison](reports/stage9/campaign.json)

## Engineering notes

<details>
<summary><strong>Find your way around the repository</strong></summary>

| Looking for | Start here |
|:--|:--|
| Submission materials and supporting evidence | [Final deliverables](reports/final/) · [Report index](reports/) |
| Design, data sources and disclosures | [Documentation](docs/) |
| Web workspace and deployment bundle | [Application](app/) |
| Data preparation, agents and allocation | [Source packages](src/) |
| Scoring, comparisons and reproduction | [Evaluation](eval/) |
| Experiment settings and cohort definitions | [Configuration](config/) · [Splits](splits/) |
| Tests for a specific feature | [Test suites](tests/) |
| Report and slide generators | [Build scripts](scripts/) |

</details>

<details>
<summary><strong>Run the app and inspect grounded answers</strong></summary>

Start `python -m app.app` from a prepared development checkout and open [localhost:8077](http://127.0.0.1:8077). The server binds to `0.0.0.0:$PORT`. Restrict network access on a local machine. The public demo uses the same development snapshots.

With `LIVE_LLM=1` and an environment key, `gemini-3.1-flash-lite` interprets briefs, questions and compound edits. Check shows any parent topics added when a narrow brief yields too few candidates. Each change has a preview before the solver runs.

Explanations cite plan-specific facts with placeholders such as `{{f12}}`. Code inserts exact values. The validator rejects raw digits, currency symbols, percent signs and unknown IDs. Resolver citations must match the explanation exactly. **5/5** recorded June rulings passed validation. Invalid rulings fall back to a one-post cap. Check the call log to distinguish live responses, recorded replies and deterministic fallbacks.

Missing credentials, exhausted limits and timeouts trigger cache or offline handling. The default limits are USD 0.01 per original brief including follow-ups and USD 0.10 per server process. Configure `LLM_PLAN_USD` and `LLM_SESSION_USD` to change them. A timeout with no receipt keeps the reservation and reports unknown cost. Process counters reset on restart. Use provider quotas for a persistent limit.

Live mode sends approved text and relevant facts to Gemini. Keep `GEMINI_API_KEY` in the environment. With explicit API authorization, `make smoke-live` or `py -3.11 -m src.llm.smoke_live` makes one potentially billable synthetic request. Clear live mode afterward. Keep `work/stage7_calls.jsonl`, keys and logs private.

</details>

<details>
<summary><strong>Prepare the private development replay</strong></summary>

Use a separate development directory with at least 8 GB free RAM and 4 GB disk. Restore exactly the private paths in the [development lock](config/development.lock.json) from the team’s approved bundle. These include the pre-cutoff projection of 1,350 allowlisted channels, `work/stage5/verified`, `work/stage9` and historical Ridge coefficients. Missing or changed inputs stop the replay. Leave `ARCHIVAL_REBUILD` unset. Never mount the original archive, unseen roster, release vault or credentials here.

Full replay verifies checksums, scores historical Intel and the two locked trend models, rebuilds dated pools, checks ten campaigns against the saved reference and runs the development Auditor and 60 allocations. It then rebuilds the fast outputs offline. The ablations use a fixed review policy across methods. Tests use empty stand-ins for held-out creators and keep fixture hashes temporary.

The app checks [snapshot hashes](config/snapshots.json). Restore matching inputs before running `python -m src.planner.prepare` and `python -m src.planner.snapshot` in a separate authorized workspace. Never replace a hash to get past a mismatch. The portfolio simulation shares a publication draw across each creator’s slots. Individual low and high scenarios use publication-weighted quantiles. Heavy-tailed outcomes can put the mean above the 90th percentile.

For an **authorized historical refit only**, use a separate copy with the verified development projection and Stage 5 files, leaving `work/stage9` absent. Run `python -m src.intel.promote` followed by `python -m src.intel.rehearse`. Keep the resulting files separate from the reviewed build. The original Stage 5 reference is `adac5e0`. Its comparison via `python -m eval.promotion` also needs the archived `ablation.json` and `scenarios.json` under `work/archived-adac5e0`.

</details>

<details>
<summary><strong>Deploy to Render or Hugging Face Spaces</strong></summary>

Run `py -3.11 -m app.package` in the prepared Windows checkout. It verifies two snapshots and produces a folder and ZIP under `work/`. Deploy only those folder contents from a private repository. The snapshots contain historical text. The generated image needs no raw archive, Parquet, model weights, release code or bundled secrets. Use `--reviewer` only for a restricted deployment.

- **[Render](https://render.com/docs/docker)** · Create a Docker web service from the generated default folder. Use its Dockerfile with `python -m app.app`. Check `/` in a fresh browser. The hosted Singapore wrapper also serves `/healthz`.
- **[Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-sdks-docker)** · Use a private Docker Space, the generated metadata and Dockerfile, `PORT=7860` and `app_port: 7860`. Test locally with `docker run --rm -p 7860:7860 spend-studio`.
- **Both hosts** · Serve over HTTPS, keep `work/` writable and use one process and replica because plan history and counters live in memory. Set `LIVE_LLM=1` and store `GEMINI_API_KEY` as a host secret only for live mode. Never set `FINAL` on the web service.

The root [Dockerfile](Dockerfile) is for reproduction. Build with `docker build -t campaign-dev .` and check the offline image with `docker run --rm --network none campaign-dev`. For a full development replay, mount the approved copy with `docker run --rm --network none -v "$PWD/work:/campaign/work" campaign-dev make reproduce`. Repeat with `make test`. Check five dates, 60 scored rows, ten baseline matches and no hash drift. Compare intervals at 1e-9 relative tolerance. Plot fonts can differ. The verified Windows run used native Python.

</details>

<details>
<summary><strong>Review brief labels and historical checks</strong></summary>

Two independent reviewers should label copies of the [blind sample](reports/stage6/brief_titles.csv), preserving order, original fields and Unicode. Append binary `gaming_headset` and `violence_adult` columns. Resolve disagreements in a third aligned file. Run `python -m eval.validation.brief_review work/a.csv work/b.csv work/adjudicated.csv`. Keep all returns private.

The archived Stage 8 build took 716.485 seconds with 27 private files. All 26 Stage 5 hashes matched. The first full comparison differed in caveat wording only. The earlier portfolio simulation covered 3/10 plans, with 92 of 115 published selections below the conditional median. The promoted model covered 5/10 tuning plans. Neither figure measures final portfolio coverage.

The [corrected development jump comparison](reports/stage8/rolling_jump.json) records the original 2.22 benchmark and the corrected 2.12 against 5.80 for the Auditor. See also the [forecast evidence](reports/stage8/forecasts.json), [allocation records](reports/stage8/ablation.json) and [synthetic release checks](tests/release/test_release.py).

</details>

---

<p align="center">
  <strong>Team Nirvana</strong> &nbsp; / &nbsp; EnCode × Live2.ai &nbsp; / &nbsp; UDGAM 27<br>
  Shreyansh Raj (Team Leader) · Ashish Kumar · Sourav Poddar
</p>

<p align="center">
  <a href="reports/final/LINKS_AND_ACCESS.txt">Submission guide</a> &nbsp; · &nbsp;
  <a href="reports/final/Spend_It_Right_Presentation.pptx">PowerPoint</a> &nbsp; · &nbsp;
  <a href="reports/final/TEAM_PITCH_AND_QA.md">Pitch and Q&amp;A</a> &nbsp; · &nbsp;
  <a href="docs/DECLARATIONS.md">AI and data disclosures</a>
</p>
