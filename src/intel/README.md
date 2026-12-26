See the repository README for current package paths and development mounts. Historical commands below predate consolidation.

# Reproduce Stage 5 on the approved development export

**PROVISIONAL** | Single-date treatment of the 2019 snapshot window awaits mentor review. Channel-prefix coverage is 16.7150%. Unknown legacy skips, cumulative crawl totals, file ordering and historical eligibility based on the full development period may bias results.

Use the repository root, 64-bit Python 3.11 and local exports matching splits/v2/manifest.json. No raw ingestion, final-period export or unseen-creator score is needed. The split verifier requires the exact bytes of the frozen inputs. Frozen files must retain their original line endings. Install dependencies listed in stage5/requirements.txt in work/stage5/deps. The stage modules never start an API, training service or test-period evaluator. Run the steps in order. Stop at a nonzero exit code.

    py -3.11 -m pip install --target work/stage5/deps -r stage5/requirements.txt
    py -3.11 -m unittest discover -s tests -p test_src.intel.py -v
    py -3.11 -m src.intel.features
    py -3.11 -m src.intel.reference
    py -3.11 -m src.intel.fit
    py -3.11 -m src.intel.evaluate
    py -3.11 -m src.intel.corrections
    py -3.11 -m src.intel.evidence
    py -3.11 -m src.intel.verify
    py -3.11 -m src.intel.drift
    py -3.11 -m src.intel.spending
    py -3.11 -m src.intel.report
    py -3.11 -m unittest discover -s tests -v

All row-level caches and model files are local under work/stage5/verified. The post-level export never enters Git. Six frozen production quantile files can be identified using grid.json. Cross-fitted models serve diagnostics only. Read the summary and interval table alongside the CSV, especially sample sizes and dates. The separate spending replay locks the full allocation grid before reading the outcomes file. Historical estimates use only development knowledge. Stage 4 remains the last approved UI.
