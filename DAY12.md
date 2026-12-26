# Day 12 operator checklist

Pre-freeze review only. No release permission is supplied here. Submit the reviewed Git commit before any real evaluation. Keep the official receipt, check the organizer freeze time and obtain explicit authorization from the team lead. No Make, Docker, GPG, SSH signatures or separate operating system required.

## Windows 11 and Python 3.11

Use a normal PowerShell session without custom Git environment overrides and a clean checkout at the submitted commit, with the pinned dependencies installed and the private files listed in config/development.lock.json under work/stage5/verified and work/stage9. Use the original processed v2 Parquet files and original verified metadata gzip. Keep all private material off Git. Never run development commands with FINAL enabled.

Verify HEAD and the peeled annotated tag match the submitted commit. The command blocks below use the lead's local checkout.

Keep two UTF-8 JSON documents in `$HOME\.spend-it-right-release`. Protect the directory with your Windows account. Use a single designated machine and account across clones. Times are UTC in YYYY-MM-DDTHH:MM:SSZ form.

* receipt.json records commit, submitted (true), receipt_id, organizer, submitted_utc and freeze_utc. Preserve the original submission evidence.
* approval.json records the same commit, tag_object (git rev-parse refs/tags/day12-freeze), receipt_sha256, organizer_freeze (same as freeze_utc), approved_utc, expires_utc, archive (absolute path), archive_sha256, model (exact ID in config/llm.yaml), authorized_requests (200), and explicit true booleans for authorized, operator_approved, sharing_approved, policy_approved, provider_approved, price_checked and redaction_reviewed. Obtain lowercase hex digests with `(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()`.

## Day 12 PowerShell commands

Run each block separately. Wait for lead approval before tagging. Check the reviewed commit on main against the submitted SHA. Never replace an existing tag.

```powershell
Set-Location "$HOME\Documents\Codex\2026-12-25\you-are-the-lead-ml-engineer" -ErrorAction Stop
$dirty = git status --porcelain
if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'Check the working tree' }
git -c tag.gpgSign=false tag -a day12-freeze -m "Day 12 reviewed submission"
if ($LASTEXITCODE -ne 0) { throw 'Tag creation failed' }
git push origin refs/tags/day12-freeze
if ($LASTEXITCODE -ne 0) { throw 'Tag push failed' }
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

Keep the full original gzip at the absolute path in approval.json. The runner verifies the published MD5, byte length and your SHA-256, the frozen v2 inputs against the manifest, the pinned Python packages, and the archived Stage 5 weights, Stage 6 Scout and Stage 9A models, vocabulary, SVD, calibration and predictions. It streams the archive once for the approved date range and roster, retaining the first valid occurrence by ID and recording unusable counts. Allow time for the large archive scan, 200 manual reviews and 200 paid calls when setting expiry.

The preflight draws exactly 100 eligible posts per stratum with one Random(42) stream over sorted SHA-256 post keys. Check every proposed redacted title for names, handles and sensitive text. Press Enter only if safe or replace identifying details with neutral redactions. Cancel before RUN ONCE if the title cannot safely be shared. The request contains the redacted title, date and latest ten visible counts only. The live provider is pinned to the declared Gemini Flash-Lite model. An invalid count scores the zero log ratio. A transport failure, changed model or missing billing information stops the run without a retry. The release timeout is 60 seconds per call.

Frozen predictions and allocations use earlier information. Intel uses the latest ten visible outcomes for the target, including in the three-post diagnostic. The three-post feature vector sees just those three historical posts. Campaign inputs exclude outcomes first available on the plan date. The locked headset rule and matched review policy apply across arms. Trend and the Auditor consume the full roster only during authorized evaluation. The reference for distrust is development-only. Each altered purchase earns zero. The five 28-day windows overlap.

Under the account journal, private.jsonl holds exact prompts, replies, metering and artifact digests. intel.json holds keyed local predictions and outcomes. local.json holds pre-provider metrics. predictions.json contains the sample predictions. results.json contains complete scores, date tables, paired creator intervals and provider cost. Keep all files private. Publish the required model name, prompt and answers only after reviewing the redactions and stripping private keys, identifiers and metadata. Inspect missingness and invalid answers. Do not rerun to repair a score.

Creator intervals use 1,000 paired resamples with replacement and seed 42. Intel entries are [estimate, lower, upper]. Positive MAE improvements favor Intel. Campaign and Auditor intervals condition on fixed allocations or flags, with repeated creators resampled together. Trend resamples creator contributions to observed growth with the forecast lists fixed. Auditor also reports paired seed intervals. These comparisons have different sampling units and do not establish independent weeks.
