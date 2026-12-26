# Day 12 operator checklist

Pre-freeze review only. No release permission is supplied here. Submit the reviewed Git commit before any real evaluation. Keep the official receipt, check the organizer freeze time and obtain explicit authorization from the team lead. No Make, Docker, GPG, SSH signatures or separate operating system required.

## Windows 11 and Python 3.11

Use a clean checkout at the submitted commit, with the pinned dependencies installed and frozen models at work/stage5/verified. Use the original processed v2 Parquet files and original verified metadata gzip. Keep all private material off Git. Never run development commands with FINAL enabled.

Only after approval, the lead creates the standard annotated tag using `git -c tag.gpgSign=false tag -a day12-freeze -m "Day 12 reviewed submission"`. Verify HEAD and the peeled tag match the submitted commit. Do not replace an existing tag.

Keep two UTF-8 JSON documents in `$HOME\.spend-it-right-release`. Protect the directory with your Windows account. Use a single designated machine and account across clones. Times are UTC in YYYY-MM-DDTHH:MM:SSZ form.

* receipt.json records commit, submitted (true), receipt_id, organizer, submitted_utc and freeze_utc. Preserve the original submission evidence.
* approval.json records the same commit, tag_object (git rev-parse refs/tags/day12-freeze), receipt_sha256, organizer_freeze (same as freeze_utc), approved_utc, expires_utc, archive (absolute path), archive_sha256, authorized_requests (200), and explicit true booleans for authorized, operator_approved, sharing_approved, policy_approved, provider_approved, price_checked and redaction_reviewed. Obtain lowercase hex digests with `(Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant()`.

The operator supplies GEMINI_API_KEY through a private environment. After authorization only, set FINAL and LIVE_LLM to 1 in the release shell. Run `py -3.11 -X utf8 -m eval.release.run` from the repository root. Close the release shell afterwards. The private working area is independent of the checkout.

The gate confirms the commit interactively before private preflight. It checks Git, dependencies, model and split hashes, projection and sample readiness. Review all disclosures before typing RUN ONCE. A failed preflight or cancellation leaves the attempt unused. Exclusive creation of journal/day12.once starts the attempt. All subsequent failures consume it. Never delete a journal, retry or switch accounts. Preserve incomplete evidence for adjudication.

This local control cannot defend against a privileged operator changing the machine, evidence or journal. A local receipt documents the lead's approval. It provides no cryptographic proof of organizer identity.
