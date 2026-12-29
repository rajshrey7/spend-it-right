# Spend It Right | Team Nirvana

**EnCode × Live2.ai · UDGAM 27**

Shreyansh Raj (Team Leader) · Ashish Kumar · Sourav Poddar

[Presentation](Spend_It_Right_Presentation.pdf) · [Six-page report](Spend_It_Right_Final_Report.pdf) · [Saved scores and intervals](final_results_summary.md) · [Render Singapore workspace](https://spend-it-right-rajshrey7.onrender.com/)

**PROVISIONAL** · [Frozen evaluation · day12-freeze · b4a17b96](https://github.com/rajshrey7/spend-it-right/commit/b4a17b966a307f4e419dd80eddab8db2b45d5f0e). [Post-freeze workspace · f83dca0](https://github.com/rajshrey7/spend-it-right/commit/f83dca0093c9b6f49d7282e80097bb6a80c68796) adds the budget curve and risk previews. Only Balanced 10% was evaluated. Past posts suggest but do not prove future results.

## Five-minute finals pitch | 300 seconds

Each speaker has 100 seconds including pauses and handoffs. Start the clock on slide one. Speak the paragraphs, use the italic lines as silent cues, and move on at the marked times. The June examples are saved development decisions. The August and September figures are final replay results.

### Shreyansh Raj · 00:00–01:40 · The buying decision

#### 00:00–00:25 · Slide 1 · 25 s

*Hold for a beat after the question.*

You have ten lakh rupees to launch a gaming headset. A creator has a huge audience and one strong video. Would you pay for their third post before you know whether they’ll publish it? We’re Team Nirvana. Spend It Right lets a buyer see what that third post costs and who else could get the money.

#### 00:25–00:55 · Slide 2 · 30 s

*Read the bars from bottom to top.*

Across five overlapping windows, buying by follower count earned just over eight million views. Our plan earned nearly twenty-five million. But a simpler optimizer using each creator’s usual views earned twenty-six million. It also led at the smaller budget. If I were buying this campaign, I’d ask what the extra review changed. Let’s follow the money through one decision.

#### 00:55–01:40 · Slide 3 · 45 s

*Point to the title shift, then the receiving creator. Leave the two override numbers visible.*

Here’s a separate six-lakh development example. The planner wanted three posts from C1288. A change in title content put this creator above almost 99 percent of the reference group for unusual activity. That flag calls for review. It cannot establish fraud.

Gemini recommended one post. The solver moved eighty thousand rupees from C1288 and forty thousand from C0906 to C0230. Lifting only that cap adds about nine lakh expected views. It also raises spend-weighted distrust by about a third of a percentage point. Ashish, how would a buyer challenge that decision?

### Ashish Kumar · 01:40–03:20 · From a question to a feasible plan

#### 01:40–02:10 · Slide 4 · 30 s

*Read the buyer’s question. Point to Review request.*

Take the question, “Why did C0275 miss the cut?” In our saved plan, forcing that creator in displaced a C0906 post and lowered the risk-adjusted score by about eighty-eight thousand points. Those are score units. Now start from ten lakh and ask for six lakh with at most two posts per creator. The buyer checks both changes before we solve again.

#### 02:10–02:45 · Slide 5 · 35 s

*Follow the arrows from the historical cutoff to approval.*

Intel predicts views from earlier history. Trend Scout ranks growing topics. The Auditor looks for unusual patterns. Gemini can review disagreements in the product. We used one fixed review policy for the final comparisons.

We subtract ten percent of the downside gap and weight each slot by its chance of publication. The solver checks every campaign limit. Today’s budget curve lets us preview a higher penalty. The frozen comparison used ten percent. Because YouNiverse collected counts across several weeks, our seven-day visibility rule is an assumption.

#### 02:45–03:20 · Slide 6 · 35 s

*Point to the green percentages, pause, then point to five out of ten.*

When a title is available, Caption beats the usual-result benchmark for both familiar and unseen creators. Its ranges cover about four posts in five and are eighteen percent narrower on average. The comparison against Gemini on two hundred posts is inconclusive.

Whole campaigns are harder. Only five of ten tuning plans landed inside the simulated range. We label that range exploratory. Sourav will show why one plan can matter so much.

### Sourav Poddar · 03:20–05:00 · The loss, the stress test and the decision

#### 03:20–03:55 · Slide 7 · 35 s

*Point to 5 August and then sweep across the remaining four groups.*

On August fifth, both ten-lakh plans missed one publication. Our plan booked fourteen slots against twenty-two. Six slots we passed over were worth at least two million views together. We lost that date by 2.36 million. Across the next four, we led by 1.31 million, or 6.3 percent. All five count. We finished 4.06 percent behind overall. The paired confidence interval includes zero.

#### 03:55–04:25 · Slide 8 · 30 s

*Give the smaller budget equal time.*

What if a fifth of the eligible creators had altered histories, and buying from them earned nothing? At ten lakh, keeping the Auditor gained 4.76 million views, about twenty-nine percent. At six lakh it lost 1.18 million. Both intervals are wide and include zero. A warning has a price. The buyer needs to see it before approving a cap.

#### 04:25–05:00 · Slides 9–10 · 35 s

*Return to the third-post question. Pause on the receipt. At 04:57, advance to the separate Thank You slide and thank the judges.*

Would I buy the third post? If I’m comfortable with the title shift, I can inspect the upside of lifting the cap. If I want less exposure, I can see exactly who gets the money instead. The buyer can ask for a different budget, review the revised plan and export a receipt. Past posts suggest but do not prove future results. Every rupee explained. Every risk visible. Every decision challengeable.

## Five checks before going live

1. Two minutes early, GET [Render Singapore /healthz](https://spend-it-right-rajshrey7.onrender.com/healthz). Expect HTTP 200 and `{"ok":true}`. Use this Gemini-free URL for ten-minute uptime checks.
2. Open the [public workspace](https://spend-it-right-rajshrey7.onrender.com/) without login. After 15 minutes idle, allow a minute to wake and retry a 502 once.
3. Start the offline backup below. Check [the local Brief screen](http://127.0.0.1:8077/) and leave the terminal open.
4. Prepare the two dated examples in separate tabs. Check the budget, date, PROVISIONAL label and response source.
5. If Render stalls, switch to localhost and announce offline replay. If both fail, use the slides and identify the recorded walkthrough.

**Prepared judging laptop** · Open a fresh cmd.exe in the repository root with Python 3.11 on PATH. Stop with Ctrl+C.

```bat
set "LIVE_LLM=0"
set "GEMINI_API_KEY="
set "FINAL="
set "PORT=8077"
set "PYTHONPATH=%CD%\work\stage5\deps"
python -B -m app.app
```

## Two-minute demo video | 120 seconds

Keep the date, budget, PROVISIONAL label and actual live, cached or fallback indicators visible. Label each case change. Capture actual answers and edits. Trim only waiting time and disclose cuts. Hide credentials and download paths.

| Time | Shot and action | Voice-over |
|---|---|---|
| 0–10 s | **Brief** · Frame ₹10,00,000 beside the product name. | “Would you spend ten lakh on the biggest audiences, or ask what the next booking buys?” |
| 10–25 s | **Brief → Check** · Enter a fresh request live, for example “Launch our wireless gaming headset for co-op PC players. Spend ten lakh rupees on views.” Check topics, any broadening and budget. Confirm and solve. | “Here’s a new request. I can check how the system understood it before committing any money.” |
| 25–40 s | **Plan** · Show spend and 4/4 limits. Click a bar to open the Creator Intelligence Drawer. Point to publication probability and uncertainty. | “The optimizer checks all four limits. Here’s what a booking costs, how likely it is to publish and how far views might fall.” |
| 40–52 s | **Why** · Cut to **10 June 2019 · ₹6L · recorded Gemini case** prepared with “Acme gaming headset 6 lakh”. Expand C1288 and zoom in on the title shift and 98.77% distrust percentile. | “Let’s challenge a saved decision. The titles changed sharply. That makes the creator unusual. It doesn’t establish fraud.” |
| 52–63 s | **Decision room** · Trace CAP 1 and 3 → 1 slots. Highlight ₹80,000 from C1288 and ₹40,000 from C0906 moving to C0230. | “Gemini recommended one post. The solver moved a total of one lakh twenty thousand rupees to C0230.” |
| 63–75 s | **Simulate override** · Click live. Hold on +9,04,066 expected views and +0.3433 percentage points of spend-weighted distrust. Close the preview. | “Ignoring that ruling adds about nine lakh projected views and increases exposure. Would you accept that trade?” |
| 75–81 s | **Compare** · On the same ₹6L case ask “Could you tell me why C0275 missed the cut?” Click Review request and show the reply. | “We can challenge a rejection without changing the plan.” |
| 81–90 s | **Compare → Check → Compare** · Return to the fresh ₹10L plan. Enter “Cut budget to 6 lakh and limit everyone to 2 posts.” Review both changes, confirm, show the spend difference and click Undo last change. | “Two changes, one solve. Compare the new bookings, then undo.” |
| 90–105 s | **Plan → Budget sensitivity** · Switch to **17 June 2019 · ₹10L**. Trace ₹2L, ₹4L, ₹6L, ₹8L, ₹10L and ₹12L. Inspect marginal views per extra lakh. Flip Balanced 10% to Conservative 25% live. | “What would another lakh buy? Now I’m increasing the downside penalty. Watch the forecast at the same budget. This is a scenario preview.” |
| 105–115 s | **Approve / Export** · Return to the restored ₹10L plan. Check version and budget, approve, download executive HTML and JSON. Show the receipt header. | “The buyer signs off on a specific allocation and keeps both the readable report and decision record.” |
| 115–120 s | **Team Nirvana** · Hold a closing card with “Past posts suggest but do not prove future results.” | “Every rupee explained. Every risk visible. Every decision challengeable.” |

## Ten questions to rehearse

### 1. Why use this when the agent-free planner earned more views?

**Shreyansh** · If replay views alone decide, choose the simpler planner. It won at both budgets. At ₹10L we earned 24,957,935 versus 26,013,681 views, **−4.06% overall**. Three facts matter to a buyer.

- **Concentration.** We lost 2,362,137 views on 5 August and led by 1,306,391 (+6.3%) across 12 August–2 September. All five overlapping windows count. The paired 95% interval for the overall gap spans −9.87M to +8.46M. We cannot claim a views advantage.
- **Risk.** With 20% of eligible histories altered and affected bookings earning zero, keeping the Auditor versus removing it gained 4.76M (+28.94%) at ₹10L and lost 1.18M at ₹6L. Both intervals are wide and include zero.
- **Control.** In the separate development demo the buyer can challenge C1288’s cap, see +9,04,066 expected views against +0.3433 percentage points of distrust, ask about a rejection and preview compound edits. That control is a reason to choose the workspace even when the simpler allocation wins. *Report pp. 4 and 6.*

### 2. Why did the planner lose on 5 August?

**Sourav** · The ₹10 lakh plans shared 12 slots. Both missed one publication. The full plan booked 14 slots against 22. It dropped three from C0417, two from C0906 and one from C0705 worth at least 2,015,252 views together. Saved totals bound that group’s contribution but cannot assign the loss to any one creator. *Report p. 5.*

### 3. Why did removing agents improve the result?

**Sourav** · At ₹10 lakh, full earned 24.96M, minus Intel 30.44M and minus Auditor 28.00M. Selecting optimistic forecasts can amplify errors. Conservative caps can exclude strong posts. Both are plausible explanations. The intervals include zero. Trend affects review priority only. The fixed review rule capped high distrust or avoidance and never multiplied expected views by trend. Removing Trend changed neither total. *Report p. 4 and [all arms](final_results_summary.md).*

### 4. Did the system see future data?

**Ashish** · We trained on labels through 2 June, chose models on 10 June–7 July and calibrated on 8–28 July. We held 150 creators out of development. Of those, 120 had eligible final posts. Plan mode never reads future titles. YouNiverse counts came from 29 October–23 November 2019. We assumed a 29 September anchor and seven-day visibility lag. Those counts cannot establish exact historical visibility. The file prefix covered 16.715% of channels. *Report p. 2.*

### 5. Would you promise the buyer an 80% range?

**Ashish** · No. Caption intervals covered 80.56% of seen posts and 79.00% of unseen posts, with a post-weighted mean width 18.35% below baseline. The separate 2,000-draw portfolio simulation covered five of ten tuning plans. We lack final portfolio coverage. Shared shocks could make independent draws misleading. *Report pp. 3 and 5.*

### 6. What exactly does the optimizer maximize?

**Ashish** · For slot k of creator i, the contribution is `p(i,k) × [E(i) − 0.10 × (E(i) − L(i))]`. The publication weight is the fraction of four earlier activity windows with at least k posts. We maximize the sum over consecutive purchased slots within budget. We need four or more creators, at most two with a million or more followers, at most three posts each and at most 35% per creator. All 80 allocations passed. *Report pp. 2 and 4.*

### 7. Is a high distrust percentile proof of fraud?

**Shreyansh** · No. It places a signal against clean reference histories. C1288’s title shift triggered a review. In the held-out Auditor test, we found 5.90 of ten alterations versus 2.05 for rolling jump, below the six-hit threshold. Spikes were weakest at 0.60/3, compared with 2.35/3 deletions and 2.95/4 swaps. Trend Scout separately scored 5.60/10 against 0.40 and 1.60. *Report pp. 2–3.*

### 8. What stops Gemini from inventing a number?

**Shreyansh** · The solver and models supply the numbers. Gemini refers to plan-specific facts using placeholders such as `{{f12}}`. Code checks citations and rejects raw digits or unknown IDs before rendering. An invalid ruling defaults to one post after validation retries. All five recorded rulings passed. The final replay used a fixed policy, so its comparisons do not measure live Gemini’s contribution. *Report pp. 1 and 6.*

### 9. Did the model beat Gemini, and what happened after the timeout?

**Ashish** · On the same 100 seen and 100 unseen posts, Caption MAE was 0.77960 and Gemini MAE was 0.82596. The paired 95% interval for Gemini minus Caption was [−0.03411, 0.11016]. That is inconclusive. The initial call timed out at 60.344 seconds. Recovery on the locked sample took 222 attempts, with 200 valid replies, 20 timeouts and two HTTP 503s. Recorded replies cost $0.010247. Failed-call usage is unknown. Organizer acceptance of recovery is unconfirmed. *Report pp. 3, 5 and 6.*

### 10. What does a plan cost and how fast is it?

**Sourav** · The five original Gemini rulings for the ₹6 lakh example cost $0.002465 together. Replaying them adds $0 in API charges. A new plan records its own call costs. Two Render trials took 10.20 and 6.00 seconds to plan, 1.90 and 1.60 seconds to answer, and 4.02 and 3.24 seconds to edit. The first plan missed the target. Hosting wake-up can add delay. *Report p. 5.*

**Disclosure.** Claude assisted with the blueprint and starter script. OpenAI Codex and Sol supported implementation, testing and documentation. Astra reviewed the build. Google Gemini (`gemini-3.1-flash-lite`) supported language tasks, recorded rulings and the matched benchmark. Brief fit remains rule-based pending human review of 200 titles.
