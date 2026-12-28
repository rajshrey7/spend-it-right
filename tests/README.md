# Test suites

Run `py -3.11 -m pytest` from the repository root in the [prepared development checkout](../README.md#engineering-notes). To focus on one area, pass its folder to pytest, for example `py -3.11 -m pytest tests/planner`.

| Suite | Coverage |
|:--|:--|
| [Ingestion](ingestion/) | Streaming, row validity, checkpoints, recovery and acceptance |
| [Guards](guards/) | Archive isolation, split membership and visibility |
| [Models](models/) | Forecast features, baselines, agent checks and ablations |
| [Planner](planner/) | Constraints, allocation, portfolio simulation, scenarios and receipts |
| [Language](language/) | Brief parsing, grounded citations, recorded replies and mocked provider calls |
| [Workspace](workspace/) | UI requests, conversational edits, human labels and cloud packaging |
| [Release](release/) | Synthetic release gates, rate limiting and recovery |

The shared [pytest fixtures](conftest.py) and [development test runner](../eval/dev_tests.py) isolate the split and plan-audit integration checks. They use development histories and empty stand-ins for held-out positions. Do not enable live provider or final-evaluation mode to run tests.
