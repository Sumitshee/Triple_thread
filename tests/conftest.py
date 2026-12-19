"""Shared test setup: a temporary lake that already holds the landing files."""
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from lake import LocalLake  # noqa: E402

BAD = "day4_bad_rows_test"


@pytest.fixture
def lake(tmp_path):
    shutil.copytree(ROOT / "data" / "landing", tmp_path / "landing")
    shutil.copytree(ROOT / "bad_rows_test" / f"batch={BAD}", tmp_path / "landing" / f"batch={BAD}")
    return LocalLake(tmp_path)
