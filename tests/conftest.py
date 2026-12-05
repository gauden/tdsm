import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pytest

from tdsm import Analysis, analyse_workbook

TESTS = Path(__file__).parent
FIXTURES = TESTS / "fixtures"
GOLDEN = TESTS / "golden"


@pytest.fixture
def workbook(tmp_path):
    """Return a function that copies a fixture workbook to a scratch folder."""

    def _copy(name: str) -> Path:
        target = tmp_path / "data" / f"{name}.xlsx"
        target.parent.mkdir(exist_ok=True)
        shutil.copy(FIXTURES / f"{name}.xlsx", target)
        return target

    return _copy


@pytest.fixture(scope="session")
def analyse():
    """Return a function that runs the analysis on a named fixture.

    Results are kept for the whole test run; an Analysis is not modified by
    reading it.
    """
    done: dict[str, Analysis] = {}

    def _run(name: str) -> Analysis:
        if name not in done:
            done[name] = analyse_workbook(FIXTURES / f"{name}.xlsx")
        return done[name]

    return _run
