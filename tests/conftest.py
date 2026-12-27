"""Give pytest the same development-only projection as eval.dev_tests."""
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="session")
def split_projection(tmp_path_factory):
    from eval.dev_tests import fixture
    root=Path.cwd()
    directory=tmp_path_factory.mktemp('development_projection')
    try:
        fixture(directory)
    finally:
        os.chdir(root)
    return directory


@pytest.fixture(autouse=True)
def isolate_split_readers(request,monkeypatch):
    # These three original integration checks expect a complete on-disk split.
    case=request.node.nodeid.replace('\\','/').split('/')[-1]
    if case.startswith('test_split.py::') or case=='test_plan_audit.py::PlanAudit::test_replay':
        from src.guard.archive import synthetic_split
        directory=request.getfixturevalue('split_projection')
        monkeypatch.chdir(directory)
        with synthetic_split(directory):
            yield
    else:
        yield
