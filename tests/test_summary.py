"""Summary statistics shown by the app."""

import numpy as np
import pytest

from tdsm.summary import histogram, summarise


def test_summary_of_uniform_stretch(analyse):
    summary = summarise(analyse("uniaxial")).set_index("measure")

    volume = summary.loc["Volume strain"]
    assert volume.per == "tetrahedron"
    assert volume.n == len(analyse("uniaxial").volumes)
    assert volume["mean"] == pytest.approx(0.1)
    assert volume["min"] == pytest.approx(0.1)
    assert volume["max"] == pytest.approx(0.1)

    area = summary.loc["Area strain"]
    assert 0 <= area["min"] <= area["median"] <= area["max"] <= 0.1 + 1e-12
    assert summary.loc["y strain, normalised", "max"] == pytest.approx(0)


def test_undefined_values_are_left_out(analyse):
    cube = analyse("cube")
    summary = summarise(cube).set_index("measure")

    # triangles lying in a plane of constant x have no x strain
    row = summary.loc["x strain, normalised"]
    assert row.n == np.isfinite(cube.strain.norm_x_strain).sum()
    assert row.n < len(cube.strain)

    # a measure with no defined value at all has no statistics
    statistics = summary[["mean", "min", "median", "max"]]
    assert np.isfinite(statistics[summary.n > 0].to_numpy()).all()
    assert statistics[summary.n == 0].isna().all(axis=None)


def test_histogram():
    assert histogram(np.array([0.0, 0.0, 0.0, 0.0, 1.0]), bins=2) == "█▃"
    assert histogram(np.array([0.0, 1.0, 3.0]), bins=4) == "██ █"
    assert histogram(np.array([np.nan, np.inf])) == ""
    assert histogram(np.array([0.1, 0.1 + 1e-16, 0.1])) == "█"
