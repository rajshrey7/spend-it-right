"""A rejected legacy call must not even hash or open its original files."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eval.baselines import baselines
from src.guard import prepare, split, usual
from src.guard.archive import archive_path, synthetic_split
from src.ingest import acceptance, prepare_youniverse
from src.ingest.storage import pq
from src.intel import features


class ArchiveIsolation(unittest.TestCase):
    def test_legacy_calls_stop_before_io(self):
        readers = (prepare.partition, prepare.datasets, split.draw, split.write_split_manifest,
                   baselines.read, baselines.run, usual.run, features.build,
                   lambda: next(features.stream(set(), set())),
                   lambda: acceptance.check_exports(Path("data/processed"), None),
                   lambda: next(prepare_youniverse.stream("yt_metadata_en.jsonl.gz")))
        # Replace every relevant reader before invoking an entry point. A bad
        # guard fails this test without ever reading a real row or roster.
        forbidden = AssertionError("Reader reached before archive authorization")
        with patch.object(Path, "open", side_effect=forbidden), \
             patch("builtins.open", side_effect=forbidden), \
             patch.object(pq, "ParquetFile", side_effect=forbidden), \
             patch.object(pq, "read_table", side_effect=forbidden), \
             patch.object(prepare, "digest", side_effect=forbidden):
            for reader in readers:
                with self.subTest(reader=reader), self.assertRaises(PermissionError):
                    reader()

    def test_checkout_cannot_be_armed(self):
        with patch.dict(os.environ, ARCHIVAL_REBUILD="1"):
            with self.assertRaises(PermissionError):
                archive_path("anything")
            with self.assertRaises(PermissionError), synthetic_split(Path.cwd()):
                self.fail("Checkout accepted as synthetic")

    def test_fixture_scope_and_path_escape(self):
        here = Path.cwd()
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, ARCHIVAL_REBUILD=""):
            root = Path(folder).resolve()
            try:
                os.chdir(root)
                with self.assertRaises(PermissionError):
                    archive_path("a")
                with synthetic_split(root):
                    self.assertEqual(archive_path("a"), root / "a")
                    for path in ("../a", str(here / "a")):
                        with self.assertRaises(PermissionError):
                            archive_path(path)
                    (root / "child").mkdir()
                    os.chdir(root / "child")
                    with self.assertRaises(PermissionError):
                        archive_path("a")
                    os.chdir(root)
                with self.assertRaises(PermissionError):
                    archive_path("a")
            finally:
                os.chdir(here)
