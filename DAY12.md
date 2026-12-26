# Day 12 operator checklist

Pre-freeze review only. No release permission is supplied here. Submit the reviewed Git commit before any real evaluation. Keep the official receipt, check the organizer freeze time and obtain explicit authorization from the team lead. No Make, Docker, GPG, SSH signatures or separate operating system required.

## Windows 11 and Python 3.11

Use a normal PowerShell session without custom Git environment overrides and a clean checkout at the submitted commit, with the pinned dependencies installed and frozen models at work/stage5/verified. Use the original processed v2 Parquet files and original verified metadata gzip. Keep all private material off Git. Never run development commands with FINAL enabled.

Only after approval, the lead creates the standard annotated tag using `git -c tag.gpgSign=false tag -a day12-freeze -m "Day 12 reviewed submission"`. Verify HEAD and the peeled tag match the submitted commit. Do not replace an existing tag.

Keep two UTF-8 JSON documents in `$HOME\.spend-it-right-release`. Protect the directory with your Windows account. Use a single designated machine and account across clones. Times are UTC in YYYY-MM-DDTHH:MM:SSZ form.

* receipt.json records commit, submitted (true), receipt_id, organizer, submitted_utc and freeze_utc. Preserve the original submission evidence.
* approval.json records the same commit, tag_object (git rev-parse refs/tags/day12-freeze), receipt_sha256, organizer_freeze (same as freeze_utc), approved_utc, expires_utc, archive (absolute path), archive_sha256, model (exact ID in config/llm.yaml), authorized_requests (200), and explicit true booleans for authorized, operator_approved, sharing_approved, policy_approved, provider_approved, price_checked and redaction_reviewed. Obtain lowercase hex digests with `(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()`.

The operator supplies GEMINI_API_KEY through a private environment. After authorization only, set FINAL and LIVE_LLM to 1 in the release shell. Run `py -3.11 -X utf8 -m eval.release.run` from the repository root. Close the release shell afterwards. The private working area is independent of the checkout.

The gate confirms the commit interactively before private preflight. It checks Git, dependencies, model and split hashes, projection and sample readiness. Review all disclosures before typing RUN ONCE. A failed preflight or cancellation leaves the attempt unused. Exclusive creation of journal/day12.once starts the attempt. All subsequent failures consume it. Never delete a journal, retry or switch accounts. Preserve incomplete evidence for adjudication.

This local control cannot defend against a privileged operator changing the machine, evidence or journal. A local receipt documents the lead's approval. It provides no cryptographic proof of organizer identity.

## Private preflight and scoring

Keep the full original gzip at the absolute path in approval.json. The runner verifies the published MD5, byte length and your SHA-256, the frozen v2 inputs against the manifest, the pinned Python packages, and all frozen Stage 5 and 6 weights it uses. It streams the archive once for the approved date range and roster, retaining the first valid occurrence by ID and recording unusable counts. Allow time for the large archive scan, 200 manual reviews and 200 paid calls when setting expiry.

The preflight draws exactly 100 eligible posts per stratum with one Random(42) stream over sorted SHA-256 post keys. Check every proposed redacted title for names, handles and sensitive text. Press Enter only if safe or replace identifying details with neutral redactions. Cancel before RUN ONCE if the title cannot safely be shared. The request contains the redacted title, date and latest ten visible counts only. The live provider is pinned to the declared Gemini Flash-Lite model. An invalid count scores the zero log ratio. A transport failure, changed model or missing billing information stops the run without a retry. The release timeout is 60 seconds per call.

Frozen predictions and allocations use earlier information. Intel uses the latest ten visible outcomes for the target, including in the three-post diagnostic. The three-post feature vector sees just those three historical posts. Campaign inputs exclude outcomes first available on the plan date. The locked headset rule and matched review policy apply across arms. Trend and the Auditor consume the full roster only during authorized evaluation. The reference for distrust is development-only. Each altered purchase earns zero. The five 28-day windows overlap.

Under the account journal, private.jsonl holds exact prompts, replies, metering and artifact digests. intel.json holds keyed local predictions and outcomes. local.json holds pre-provider metrics. predictions.json contains the sample predictions. results.json contains complete scores, date tables, paired creator intervals and provider cost. Keep all files private. Publish the required model name, prompt and answers only after reviewing the redactions and stripping private keys, identifiers and metadata. Inspect missingness and invalid answers. Do not rerun to repair a score.

Creator intervals use 1,000 paired resamples with replacement and seed 42. Intel entries are [estimate, lower, upper]. Positive MAE improvements favor Intel. Campaign and Auditor intervals condition on fixed allocations or flags, with repeated creators resampled together. Trend resamples creator contributions to observed growth with the forecast lists fixed. Auditor also reports paired seed intervals. These comparisons have different sampling units and do not establish independent weeks.
