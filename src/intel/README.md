# Influencer Intel | Reference models and development

The [Stage 17 comparison](../../reports/stage17/ensemble.md) runs independently of the models serving the workspace.

PROVISIONAL. YouNiverse prefix coverage is 16.715%. Mentor Q&A is unavailable. The 2019-09-29 anchor and seven-day visibility lag are documented assumptions. See the [data note](../../docs/DATA_NOTE.md) for crawl gaps and date boundaries.

Use the root README and requirements.txt. The supported replay is python -m eval.reproduce with the authorized development bundle. For saved predictions use python -m eval.reproduce --fast. Use python -m eval.dev_tests for isolated integration tests. The Stage 5 fitting scripts are historical and excluded from reproduction. Production weights remain in work/stage5/verified. Grid choices and calibration evidence are in reports/stage5.
