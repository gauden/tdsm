import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pytest  # noqa: E402

from tdsm.data_manager import DataManager  # noqa: E402

TESTS = Path(__file__).parent
FIXTURES = TESTS / "fixtures"
GOLDEN = TESTS / "golden"
DIM = "512, 1024, 20"


@pytest.fixture
def isolated_home(tmp_path, monkeypatch):
    """Keep the ~/.tdsm settings file out of the real home directory."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    return home


@pytest.fixture
def workbook(tmp_path, isolated_home):
    """Return a function that copies a fixture workbook to a scratch folder."""

    def _copy(name: str) -> Path:
        target = tmp_path / "data" / f"{name}.xlsx"
        target.parent.mkdir(exist_ok=True)
        shutil.copy(FIXTURES / f"{name}.xlsx", target)
        return target

    return _copy


@pytest.fixture
def analyse(workbook):
    """Return a function that runs the analysis on a named fixture."""

    def _run(name: str) -> DataManager:
        return DataManager(str(workbook(name)), dim=DIM)

    return _run
