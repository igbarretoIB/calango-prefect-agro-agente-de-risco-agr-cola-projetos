"""Testes da persistência versionada de snapshots do pipeline."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flows.storage import load_latest_snapshot, save_snapshot


class SnapshotStorageTests(unittest.TestCase):
    """Testa versionamento dos snapshots e leitura do ponteiro mais recente."""

    def test_preserves_run_history_and_reads_latest_snapshot(self) -> None:
        """Preserva arquivos por execução e carrega o último snapshot."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            with patch.dict(os.environ, {"CLIMATE_DATA_DIR": temporary_directory}):
                first = save_snapshot(
                    "coletas",
                    "2026-12-13",
                    {"run_id": "run-1", "total_municipalities": 20},
                )
                second = save_snapshot(
                    "coletas",
                    "2026-12-13",
                    {"run_id": "run-2", "total_municipalities": 19},
                )
                latest = load_latest_snapshot("coletas", "2026-12-13")

                self.assertTrue(first.is_file())
                self.assertTrue(second.is_file())
                self.assertEqual(latest["run_id"], "run-2")
                self.assertEqual(
                    len(list(Path(temporary_directory).glob("coletas/*/*.json"))),
                    3,
                )


if __name__ == "__main__":
    unittest.main()
