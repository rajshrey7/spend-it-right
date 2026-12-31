<h1 align="center">Spend It Right</h1>
<p align="center"><em>Four-agent creator marketing decision workspace backed by an exact dynamic-programming solver.</em></p>

<p align="center">
  <a href="reports/submission/Spend_It_Right_Team_Nirvana_Report.pdf"><img alt="EnCode x Live2.ai · UDGAM 27" src="https://img.shields.io/badge/EnCode%20x%20Live2.ai%20%C2%B7%20UDGAM%2027-0F3D2E?style=flat-square"></a>
  <a href="reports/submission/Spend_It_Right_Team_Nirvana_Report.pdf"><img alt="Objective Estimate · 40/40" src="https://img.shields.io/badge/Objective%20Estimate%20%C2%B7%2040%2F40-067457?style=flat-square"></a>
  <a href="https://github.com/rajshrey7/spend-it-right/commit/9472b467c3c1cbf64ebf9c8a234c253c7be6d4e3"><img alt="Evaluated Commit · 9472b46" src="https://img.shields.io/badge/Evaluated%20Commit%20%C2%B7%209472b46-414B68?style=flat-square"></a>
  <a href="#quickstart--reproducibility"><img alt="Python 3.11" src="https://img.shields.io/badge/Python%203.11-315A86?style=flat-square"></a>
  <a href="https://spend-it-right-rajshrey7.onrender.com/"><img alt="Live Demo · Render" src="https://img.shields.io/badge/Live%20Demo%20%C2%B7%20Render-5849BD?style=flat-square"></a>
</p>

<p align="center">
  <strong><a href="https://spend-it-right-rajshrey7.onrender.com/">Live Demo ↗</a> &nbsp; · &nbsp;
  <a href="https://drive.google.com/file/d/1vEAKvoFC6sJeN3ysAHR_psvFRVxzgqpF/view?usp=drivesdk">2-Minute Demo Video ↗</a> &nbsp; · &nbsp;
  <a href="reports/submission/Spend_It_Right_Team_Nirvana_Report.pdf">5-Page PDF Report</a> &nbsp; · &nbsp;
  <a href="reports/submission/Spend_It_Right_Team_Nirvana_Deck.pptx">10-Slide Deck</a></strong>
</p>

## At a glance

- **Reallocate live.** Change the budget or drop a creator. The solver rebuilds the plan under four campaign limits.
- **Prevent look-ahead.** Only outcomes at least seven days old enter the forecast. Future captions stay out of spending decisions.
- **Challenge a ruling.** Gemini 3.1 Flash Lite cites `{{f1}}`–`{{f12}}`. The validator permits zero freehand numeric literals and fills each value from plan facts.
- **Export the decision.** Download an HTML report or JSON receipt with the forecast, edits and 28-day replay.

## Final evaluation scorecard

[Evaluated commit `9472b467c3c1cbf64ebf9c8a234c253c7be6d4e3`](https://github.com/rajshrey7/spend-it-right/commit/9472b467c3c1cbf64ebf9c8a234c253c7be6d4e3) · [Methods and results](reports/submission/Spend_It_Right_Team_Nirvana_Report.pdf)

Our estimate covers the 40 objective marks from evaluating commit 9472b46 prior to the January 2 freeze, following an earlier evaluation run. Organisers determine official eligibility and marks.

| Criterion | Estimate | Result | Comparison |
| :--- | ---: | :--- | :--- |
| **Seen Intel** | **12/12** | 29,546 posts from 1,108 creators. MAE **0.60155** vs 0.77608 Always-0. Gain +0.17454 [+0.14994, +0.20125]. | 100 paired posts. Intel **0.57091** vs Gemini 0.75623. Gain +0.18532 [+0.08343, +0.29130]. |
| **Unseen Intel** | **6/6** | 2,562 posts from 120 creators. MAE **0.64549** vs 0.82065 Always-0. Gain +0.17516 [+0.11864, +0.22573]. | 100 paired posts. Intel **0.65356** vs Gemini 0.92958. Gain +0.27602 [+0.14216, +0.42127]. |
| **Prediction Ranges** | **4/4** | Seen **79.03%** coverage, width 1.973 vs 3.024 (34.8% narrower). | Unseen **78.26%** coverage, width 2.034 vs 3.024 (32.7% narrower). |
| **Trend Scout** | **4/4** | **5.60/10** top-ten hits [2.60, 6.20] across five forecasts. | Last month 0.40 and random 1.60. |
| **Campaign Auditor** | **4/4** | **7.50/10** detections across 20 draws. Seed interval [7.25, 7.80], creator interval [6.40, 8.55]. | Jump baseline 2.05/10. |
| **Spending Plan** | **10/10** | **₹10L** <br> **26,079,653** vs 25,148,726 agent-free and 8,104,079 most-followed (+3.70% vs agent-free).<br>Stress with Auditor **19,791,078** vs 16,494,842 without. | **₹6L** <br> **21,356,453** vs 21,095,960 agent-free and 2,476,144 most-followed (+1.23% vs agent-free).<br>Stress with Auditor **15,209,491** vs 13,948,335 without. |

**How to read the table.** Intel measures mean absolute error on log view ratios. Positive gains mean lower error. Each 95% interval for an Intel gain uses 1,000 paired creator resamples. Always-0 predicts the median of the ten latest eligible posts. Gemini received the 200 paired posts only.

The prediction ranges target 80% coverage. The rubric accepts 75–85%. Widths are in log units.

**On those 200 posts**, Intel scored 0.61224 vs 0.84290 for Gemini (27.37% lower error). All replies were valid. Recorded API cost was USD 0.01029450.

**Spending totals** count historical views over five overlapping 28-day windows. Under stress, bookings from the 20% of creators with altered histories earn zero views. The Auditor protected **3,296,236 views at ₹10L** and **1,261,156 at ₹6L**. The clean and stress gain intervals include zero. At ₹10L the 95% interval versus agent-free spans −10.72M to +12.83M views. Judges score spending reasoning separately.

## System architecture

```mermaid
flowchart TD
    guard["Temporal Guard (7-day lag)"] --> intel["Influencer Intel"]
    guard --> trend["Trend Scout"]
    guard --> audit["Campaign Auditor"]
    intel --> resolver["Grounded Gemini Resolver"]
    trend --> resolver
    audit --> resolver
    resolver --> solver["Exact DP Solver (4 Hard Limits)"]
    solver --> workspace["Command Center & Receipts"]
```

**Objective** · Maximise the sum of slot values, where each slot contributes `P(publish) × [expected views − 0.10 × (expected views − lower views)]`.

Within budget, book at least **4 creators**, at most **2 accounts with 1M+ followers**, at most **3 posts per creator** and at most **35% of the budget per creator**.

## Interactive workspace tour

[Open the demo](https://spend-it-right-rajshrey7.onrender.com/) and enter `Acme gaming headset 10 lakh`. A sleeping Render instance may take a minute to wake.

| Workspace | Try this |
| :--- | :--- |
| **Command Center** | Change ₹10L to ₹6L. See which bookings move, compare the forecast and undo the change. |
| **Grounded Resolver** | Open Agent Room. Follow the evidence behind `{{f1}}`–`{{f12}}` and simulate overriding a ruling. |
| **17D-v2 Auditor Lab** | Select **C0330** if booked, or choose another booked creator. Try a fivefold spike, missing history or title swap and compare the risk scores. |
| **28-Day Time Machine & Receipts** | Approve a plan, scrub to day 28 and compare views with both baselines. Export HTML or JSON. |

## Quickstart & reproducibility

### Reproduce Main Results

From a checkout of `main`, run this one command with Python 3.11. No install, API key or network access is needed for the six tables.

```bash
python scripts/reproduce_results.py
```

The script verifies the [saved aggregate inputs](reports/final_repro/aggregates.json) against SHA-256, then recomputes paired gains, interval reductions, weekly and seed averages, and the totals across 80 plans. Intel errors, range widths and bootstrap intervals come from saved summaries. [Replay scope and provenance](reports/final_repro/README.md) · [Data download script](src/ingest/download.py).

We exclude the raw YouNiverse archive to minimise exposure of creator data and respect third-party video rights. The metadata carries [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

### Run the demo

The evaluation used [revision 9472b46](https://github.com/rajshrey7/spend-it-right/commit/9472b467c3c1cbf64ebf9c8a234c253c7be6d4e3). The latest main branch also includes the offline results command.

Install Git and 64-bit Python 3.11. The first install needs internet access. The packaged demo runs offline without an API key.

```bash
git clone https://github.com/rajshrey7/spend-it-right.git
cd spend-it-right
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux. Then choose a command.

```bash
python scripts/reproduce.py            # Launch the demo
python scripts/reproduce.py --results  # Replay the six results tables and exit
```

Open [localhost:8077](http://localhost:8077/). In demo mode the launcher verifies packaged assets, installs dependencies, runs workspace tests and makes a sample prediction before starting the server.

<details>
<summary><strong>Repository layout, offline checks and Docker</strong></summary>

| Path | Contents |
| --- | --- |
| [app/](app/) | Campaign workspace, scenario controls and replay |
| [src/](src/) | Forecasting, agent logic, grounding and allocation |
| [eval/](eval/) | Baselines, replay scoring and uncertainty calculations |
| [tests/](tests/) | Leakage, planner, grounding and synthetic pipeline checks |
| [config/artifacts_sha256.json](config/artifacts_sha256.json) | Packaged demo checksums |
| [reports/submission/](reports/submission/) | Report and slide deck |

Use `python scripts/reproduce.py --check` to verify and exit, or `python scripts/reproduce.py --serve` after installing dependencies. The demo uses a development snapshot. Private scoring requires separate access.

```bash
docker build -t spend-it-right .
docker run --rm -p 127.0.0.1:8077:8077 -e PORT=8077 spend-it-right
```

The evaluated revision predates the uptime workflow and these submission materials. [View the evaluated source](https://github.com/rajshrey7/spend-it-right/tree/9472b467c3c1cbf64ebf9c8a234c253c7be6d4e3) · [Architecture notes](docs/ARCHITECTURE.md)

</details>

## Limitations, caveats & disclosures

- **Data.** [YouNiverse](https://doi.org/10.5281/zenodo.4650046) covers a 16.715% prefix skewed toward gaming and tech. We assumed a 2019-09-29 anchor and seven-day lag. The 29 October–23 November 2019 crawl gave posts unequal exposure. Median log ratios moved from −0.0562 in June to −0.0350 on 1–7 July.
- **Brief fit.** Rules screen for relevance and sensitive topics. Human labels are pending. Historical views cannot establish incremental advertising impact.
- **Ablations.** `minus_trend` changed clean views by 0.0 because trends prioritise review. `minus_intel` earned 22,905,325 at ₹6L and 26,762,828 at ₹10L, ahead of the full plan on both clean point estimates. The paired intervals span zero.
- **Sparse history and spikes.** With three earlier posts, unseen MAE rose to 0.9938 versus 0.8206 for Always-0. The Auditor caught 0.55/3 spikes versus 0.65/3 for jump.
- **Credits.** Manoel Horta Ribeiro and Robert West released the metadata under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We filtered, deduplicated and pseudonymised it. Claude assisted with design, OpenAI Codex supported implementation and writing, Astra reviewed the system and Gemini supported resolution and the paired comparison. [Data note](docs/DATA_NOTE.md) · [Models, libraries and AI tools](docs/DECLARATIONS.md)

---

<p align="center"><strong>Team Nirvana — Shreyansh Raj (Team Leader), Ashish Kumar, Sourav Poddar</strong><br>EnCode × Live2.ai · UDGAM 27</p>
