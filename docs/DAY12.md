# Day 12 operator checklist (archived)

**The one-time local evaluation is complete.** Keep `day12-freeze` at `b4a17b966a307f4e419dd80eddab8db2b45d5f0e`. The original procedure below is preserved for audit only. Do not use the historical replacement commands, repeat the evaluation or send the sample again. See the [saved results](../reports/final/final_results_summary.md) and [sanitized Gemini sample](../reports/final/gemini_200_responses.jsonl). After the first 60.344-second timeout, separate recovery took 222 attempts for 200 valid replies costing $0.010247. Failed-call charges are unknown. Organizer acceptance is unconfirmed.

The [public Render Singapore demo](https://spend-it-right-rajshrey7.onrender.com/) needs no login or release credentials. After 15 minutes idle, the free service may take about 25 seconds or longer to wake. It uses development snapshots. Past posts suggest but do not prove future results.

## Historical pre-freeze requirements

Submit the reviewed Git commit before any real evaluation. Keep the official receipt, check the organizer freeze time and obtain explicit authorization from the team lead. No Make, Docker, GPG, SSH signatures or separate operating system required.

## Windows 11 and Python 3.11

Use a normal PowerShell session without custom Git environment overrides and a clean checkout at the submitted commit, with the pinned dependencies installed and the private files listed in config/development.lock.json under work/stage5/verified and work/stage9. Use the original processed v2 Parquet files and original verified metadata gzip. Keep all private material off Git. Never run development commands with FINAL enabled.

Verify HEAD and the peeled annotated tag match the submitted commit. The command blocks below use the lead's local checkout.

Keep two UTF-8 JSON documents in `$HOME\.spend-it-right-release`. Protect the directory with your Windows account. Use a single designated machine and account across clones. Times are UTC in YYYY-MM-DDTHH:MM:SSZ form.

* receipt.json records commit, submitted (true), receipt_id, organizer, submitted_utc and freeze_utc. Preserve the original submission evidence.
* approval.json records the same commit, tag_object (git rev-parse refs/tags/day12-freeze), receipt_sha256, organizer_freeze (same as freeze_utc), approved_utc, expires_utc, archive (absolute path), archive_sha256, model (exact ID in config/llm.yaml), authorized_requests (200), and explicit true booleans for authorized, operator_approved, sharing_approved, policy_approved, provider_approved, price_checked and redaction_reviewed. Obtain lowercase hex digests with `(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()`.

## Day 12 PowerShell commands

**Hold for the paced baseline.** The tag already pointed to `134e8d9` when the pacing change was prepared. The replacement block below documents the earlier transition from `f548a5b` and must not be reused for this change. The paced code requires a separately reviewed and submitted commit, matching authorized tag and valid release evidence. Preserve existing evidence for review.

Run each block separately. The prior annotated `day12-freeze` tag points to `f548a5b`. Only the designated lead may replace **that exact tag** once, with explicit authorization and only if the organizer permits the change. Review and submit the final `main` commit including the documentation updates. Use the full SHA from the organizer's submission evidence. Do not assume that the Stage 12.1 code commit is the final submission.

Stop if a prior local receipt, approval or journal exists, another operator can update the tag, or the submitted commit differs from local or remote `main`. Coordinate an exclusive update window because the force push can overwrite a concurrent tag change. No other ref may be forced. Complete the replacement and verify both tag targets **before** enabling release mode, creating the local receipt, running private preflight or authorizing the one-time evaluation.

```powershell
Set-Location "$HOME\Documents\Codex\2026-12-25\you-are-the-lead-ml-engineer" -ErrorAction Stop
$dirty = git status --porcelain
if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Check the working tree' }
$prior = '97926886d6b1bfdc674308752aa8edee143973dd'
$priorCommit = 'f548a5b952ae367c8981001b6825f15afa132c3c'
$submitted = Read-Host 'Full reviewed commit SHA from the organizer receipt'
if ($submitted -cnotmatch '^[0-9a-f]{40}$' -or (git branch --show-current) -ne 'main' -or (git rev-parse HEAD) -ne $submitted) { throw 'Check submitted main commit' }
if ((git rev-parse refs/tags/day12-freeze) -ne $prior -or (git rev-parse 'refs/tags/day12-freeze^{commit}') -ne $priorCommit) { throw 'Unexpected local tag' }
foreach ($name in 'receipt.json','approval.json','journal') {
    if (Test-Path -LiteralPath "$HOME\.spend-it-right-release\$name") { throw 'Existing release evidence. Stop for review.' }
}
if ((Read-Host 'Only with explicit lead authorization, type REPLACE f548a5b') -cne 'REPLACE f548a5b') { throw 'Cancelled' }
$remote = git ls-remote origin refs/heads/main refs/tags/day12-freeze
if ($LASTEXITCODE -ne 0 -or $remote -notcontains "$submitted`trefs/heads/main" -or $remote -notcontains "$prior`trefs/tags/day12-freeze") { throw 'Remote references differ' }
git -c tag.gpgSign=false tag -fa day12-freeze $submitted -m "Day 12 reviewed submission"
if ($LASTEXITCODE -ne 0 -or (git rev-parse 'refs/tags/day12-freeze^{commit}') -ne $submitted) { throw 'Tag replacement failed' }
git push origin --force refs/tags/day12-freeze
if ($LASTEXITCODE -ne 0) { throw 'Stop and reconcile the local and remote tags with the lead' }
$newTag = git rev-parse refs/tags/day12-freeze
$remote = git ls-remote origin refs/heads/main refs/tags/day12-freeze 'refs/tags/day12-freeze^{}'
if ($LASTEXITCODE -ne 0 -or $remote -notcontains "$submitted`trefs/heads/main" -or $remote -notcontains "$newTag`trefs/tags/day12-freeze" -or $remote -notcontains "$submitted`trefs/tags/day12-freeze^{}") { throw 'Stop. Remote verification failed' }
```

After the actual organizer freeze, open a dedicated release shell. Use the real receipt details, official UTC times and absolute gzip path. Enter APPROVE only with authority for all listed checks. The helper hashes the archive and refuses to overwrite prior evidence. If both files already exist, review them and skip receipt creation. Leave FINAL enabled only in this dedicated shell.

```powershell
Set-Location "$HOME\Documents\Codex\2026-12-25\you-are-the-lead-ml-engineer" -ErrorAction Stop
$env:FINAL = '1'
py -3.11 -X utf8 -m eval.release.receipt
if ($LASTEXITCODE -ne 0) { throw 'Check the receipt' }
$env:LIVE_LLM = '1'
if (-not $env:GEMINI_API_KEY) {
    $env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Gemini API key' -AsSecureString)).Password
}
py -3.11 -X utf8 -m eval.release.run --preflight
if ($LASTEXITCODE -ne 0) { throw 'Stop at preflight' }
```

Private preflight opens the protected inputs, builds the projection and allocations and asks for 200 caption reviews. It exits before scoring, paid calls and the one-time journal claim. Do not run it during development. The final command repeats these checks and reviews because no private preparation is persisted. Allow time for both passes. Only after preflight success and a second human decision, in the same shell, enter the submitted SHA when asked and type RUN ONCE only to authorize the 200 paid Gemini requests and scoring.

```powershell
py -3.11 -X utf8 -m eval.release.run
if ($LASTEXITCODE -ne 0) { throw 'Stop and inspect the journal. Do not retry.' }
```

Close the release shell afterwards, including on error. A failure after the exclusive claim consumes the attempt. Preserve the journal for review.

The gate confirms the commit interactively before private preflight. It checks Git, dependencies, model and split hashes, projection and sample readiness. Review all disclosures before typing RUN ONCE. A failed preflight or cancellation leaves the attempt unused. Exclusive creation of journal/day12.once starts the attempt. All subsequent failures consume it. Never delete a journal, retry or switch accounts. Preserve incomplete evidence for adjudication.

This local control cannot defend against a privileged operator changing the machine, evidence or journal. A local receipt documents the lead's approval. It provides no cryptographic proof of organizer identity.

## Private preflight and scoring

The separate development audit checks **75 distinct artifacts** from the public, fast and private profiles of `config/development.lock.json` (33 + 4 + 39 entries, one shared path). The release gate independently checks **45** of those artifacts in `eval/release/gate.py:71–79` before preparation and again before claiming the attempt. These cover the selected configuration, split manifests, Stage 5 reports, Scout model files, archived text weights and Stage 9A inputs. Private projection and archive checks are separate. A successful release preflight does not certify every development report.

Keep the full original gzip at the absolute path in approval.json. The runner verifies the published MD5, byte length and your SHA-256, the frozen v2 inputs against the manifest, the pinned Python packages, and the archived Stage 5 weights, Stage 6 Scout and Stage 9A models, vocabulary, SVD, calibration and predictions. It streams the archive once for the approved date range and roster, retaining the first valid occurrence by ID and recording unusable counts. Allow time for the large archive scan, 200 manual reviews and 200 paid calls when setting expiry.

The preflight draws exactly 100 eligible posts per stratum with one Random(42) stream over sorted SHA-256 post keys. Check every proposed redacted title for names, handles and sensitive text. Press Enter only if safe or replace identifying details with neutral redactions. Cancel before RUN ONCE if the title cannot safely be shared. The request contains the redacted title, date and latest ten visible counts only. The live provider is pinned to the declared Gemini Flash-Lite model. An invalid count scores the zero log ratio. The release timeout is 60 seconds per call.

Allow at least 16 minutes 35 seconds from the first request start to the last, plus response time and any delays. The final baseline spaces starts at least five seconds apart, including retries. Only an explicit HTTP 429 permits resending the identical prompt within the same claimed run. Up to three retries wait 10, 20 and 40 seconds respectively, or longer if requested by Retry-After. The runner stops if the requested wait exceeds 120 seconds or would reach approval expiry. Scheduled backoffs appear as `rate_limit` in the private journal. There are still 200 scored prompts, but rejected attempts can increase HTTP traffic. Avoid concurrent project usage and verify quota before authorizing. Timeouts, other HTTP errors, model changes and missing metering stop the run. Never restart a claimed run.

Frozen predictions and allocations use earlier information. Intel uses the latest ten visible outcomes for the target, including in the three-post diagnostic. The three-post feature vector sees just those three historical posts. Campaign inputs exclude outcomes first available on the plan date. The locked headset rule and matched review policy apply across arms. Trend and the Auditor consume the full roster only during authorized evaluation. The reference for distrust is development-only. Each altered purchase earns zero. The five 28-day windows overlap.

Under the account journal, private.jsonl holds exact prompts, replies, metering and artifact digests. intel.json holds keyed local predictions and outcomes. local.json holds pre-provider metrics. predictions.json contains the sample predictions. results.json contains complete scores, date tables, paired creator intervals and provider cost. Keep all files private. Publish the required model name, prompt and answers only after reviewing the redactions and stripping private keys, identifiers and metadata. Inspect missingness and invalid answers. Do not rerun to repair a score.

Creator intervals use 1,000 paired resamples with replacement and seed 42. Intel entries are [estimate, lower, upper]. Positive MAE improvements favor Intel. Campaign and Auditor intervals condition on fixed allocations or flags, with repeated creators resampled together. Trend resamples creator contributions to observed growth with the forecast lists fixed. Auditor also reports paired seed intervals. These comparisons have different sampling units and do not establish independent weeks.
