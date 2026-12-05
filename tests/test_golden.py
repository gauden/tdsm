"""Regression tests against the published (Python 2.7) version.

tests/golden/<fixture>/*.csv were produced by running the code tagged
`published-pnas-2017` on the fixture workbooks; see
tests/golden/legacy/make_golden.sh. The port must reproduce every value.

Rows are matched on the shape they describe (triangle, edge, tetrahedron or
point id), not on row position: the published code's row order depended on
Python 2 dict ordering.
"""

import numpy as np
import pandas as pd
import pytest

from conftest import GOLDEN

# The cube's eight corners lie on one sphere, so its Delaunay triangulation is
# not unique and need not match between Qhull versions. It is covered by the
# analytical tests instead.
SCENARIOS = ["uniaxial", "rotation", "uniaxial_rotation", "random"]

# table name -> (DataManager attribute, key column or None for the index)
TABLES = {
    "Strain": ("strains_df", "triangles"),
    "Shear": ("shear_df", "triangles"),
    "Lengths": ("lengths_df", "triangles"),
    "Edges": ("edges_df", "edges"),
    "Areas": ("areas_df", "triangles"),
    "Volumes": ("volumes_df", "tetras"),
    "Displacement_Origin": ("displace_df_orig", None),
    "Displacement_Mean": ("displace_df_mean", None),
}


def keyed(df: pd.DataFrame, key: str | None) -> pd.DataFrame:
    """Index a table by its key, as text, and sort it."""
    if key is not None:
        df = df.set_index(df[key].map(str)).drop(columns=key)
    df.index = df.index.map(str)
    return df.sort_index()


@pytest.fixture(scope="module")
def results():
    cache = {}

    def _get(analyse, scenario):
        if scenario not in cache:
            cache[scenario] = analyse(scenario)
        return cache[scenario]

    return _get


@pytest.mark.parametrize("scenario", SCENARIOS)
@pytest.mark.parametrize("table", TABLES)
def test_matches_published_version(scenario, table, analyse, results):
    attribute, key = TABLES[table]
    dm = results(analyse, scenario)

    actual = keyed(getattr(dm, attribute).copy(), key)
    expected = keyed(
        pd.read_csv(GOLDEN / scenario / f"{table}.csv", index_col=0), key
    )

    assert list(actual.index) == list(expected.index)
    assert sorted(actual.columns) == sorted(expected.columns)

    numeric = [c for c in expected.columns if expected[c].dtype != object
               and not pd.api.types.is_string_dtype(expected[c])]
    assert numeric, "no numeric columns compared"
    np.testing.assert_allclose(
        actual[numeric].to_numpy(dtype=float),
        expected[numeric].to_numpy(dtype=float),
        rtol=1e-9,
        atol=1e-9,
        equal_nan=True,
    )
