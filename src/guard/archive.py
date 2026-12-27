"""Quarantine historical pre-projection readers from development and release."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
import os


_checkout = Path(__file__).resolve().parents[2]
_fixture = ContextVar("synthetic_split_root", default=None)


@contextmanager
def synthetic_split(directory):
    """Trust only the directory populated by the synthetic test harness."""
    root = Path(directory).resolve(strict=True)
    if root == _checkout or (root / ".git").exists():
        raise PermissionError("A checkout cannot be a synthetic split")
    token = _fixture.set(root)
    try:
        yield
    finally:
        _fixture.reset(token)


def require_archive():
    # FINAL is never a shortcut into old readers. The release runner has its
    # own authorization, manifest verification and private projection loader.
    root = Path.cwd().resolve()
    if os.getenv("FINAL") == "1" or root == _checkout:
        raise PermissionError("Archived inputs disabled in development and release")
    if _fixture.get() is not None:
        if _fixture.get() != root:
            raise PermissionError("Synthetic split directory changed")
    else:
        if os.getenv("ARCHIVAL_REBUILD") != "1" or (root / ".git").exists():
            raise PermissionError("Use the verified development projection")
    return root


def archive_path(name):
    """Reject absolute, redirected and escaping inputs before hashing or reading."""
    root = require_archive()
    relative = Path(name)
    path = root / relative
    if (relative.anchor or ".." in relative.parts or path.resolve() != path
            or (path.is_file() and path.stat().st_nlink > 1)):
        raise PermissionError("Unsafe archival input")
    return path
