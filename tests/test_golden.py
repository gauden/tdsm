"""Regression tests against the published (Python 2.7) version.

tests/golden/<fixture>/*.csv were produced by running the code tagged
`published-pnas-2017` on the fixture workbooks; see
tests/golden/legacy/make_golden.sh. Every value must be reproduced, apart
from the two deliberate changes made in version 2.0 (see `as_published`).

Rows are matched on the shape they describe (triangle, edge, tetrahedron or
point id), not on row position: the published code's row order depended on
Python 2 dict ordering, and rows are now in order of vertex index.
"""

import numpy as np
import pandas as pd
import pytest
from conftest import GOLDEN

# The cube's eight corners lie on one sphere, so its Delaunay triangulation is
# not unique and need not match between Qhull versions. It is covered by the
# analytical tests instead.
SCENARIOS = ["uniaxial", "rotation", "uniaxial_rotation", "random"]

# table name -> (Analysis attribute, key column or None for the index)
TABLES = {
    "Strain": ("strain", "triangles"),
    "Shear": ("shear", "triangles"),
    "Lengths": ("lengths", "triangles"),
    "Edges": ("edges", "edges"),
    "Areas": ("areas", "triangles"),
    "Volumes": ("volumes", "tetras"),
    "Displacement_Origin": ("displacement_origin", None),
    "Displacement_Mean": ("displacement_mean", None),
}


def keyed(df: pd.DataFrame, key: str | None) -> pd.DataFrame:
    """Index a table by its key, as text, and sort it."""
    if key is not None:
        df = df.set_index(df[key].map(str)).drop(columns=key)
    df.index = df.index.map(str)
    return df.sort_index()


def face_neighbour_average(volumes: pd.DataFrame, values: pd.Series) -> pd.Series:
    """Average `values` over each tetrahedron and those sharing a face with it,
    weighted by volume before deformation. Written independently of tdsm."""
    tetras = [frozenset(eval(t)) for t in volumes.index]
    out = []
    for tet in tetras:
        group = np.array([len(tet & other) >= 3 for other in tetras])
        weights = volumes.Before[group] / volumes.Before[group].sum()
        out.append((values[group] * weights).sum())
    return pd.Series(out, index=volumes.index)


def as_published(table: str, df: pd.DataFrame) -> pd.DataFrame:
    """Express a current table in the form the published version gave it.

    Areas: the published "area strain" columns held the mean strain of a
    triangle's edges, which is now reported as `mean_edge_strain`; the true
    area strain columns and the After area are new.

    Volumes: the published volume strain was an absolute value.
    """
    if table == "Areas":
        return df.drop(columns=["After", "area_strain", "norm_area_strain"]).rename(
            columns={
                "Before": "areas",
                "mean_edge_strain": "mean_area_strain",
                "norm_mean_edge_strain": "norm_area_strain",
            }
        )
    if table == "Volumes":
        df = df.copy()
        df["volume_strain"] = df.volume_strain.abs()
        df["norm_volume_strain"] = face_neighbour_average(df, df.volume_strain)
        return df
    return df


@pytest.mark.parametrize("scenario", SCENARIOS)
@pytest.mark.parametrize("table", TABLES)
def test_matches_published_version(scenario, table, analyse):
    attribute, key = TABLES[table]
    dm = analyse(scenario)

    actual = as_published(table, keyed(getattr(dm, attribute).copy(), key))
    expected = keyed(pd.read_csv(GOLDEN / scenario / f"{table}.csv", index_col=0), key)

    assert list(actual.index) == list(expected.index)
    assert sorted(actual.columns) == sorted(expected.columns)

    numeric = [
        c
        for c in expected.columns
        if expected[c].dtype != object and not pd.api.types.is_string_dtype(expected[c])
    ]
    assert numeric, "no numeric columns compared"
    np.testing.assert_allclose(
        actual[numeric].to_numpy(dtype=float),
        expected[numeric].to_numpy(dtype=float),
        rtol=1e-9,
        atol=1e-9,
        equal_nan=True,
    )


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_normalised_volume_strain_is_signed_neighbour_average(scenario, analyse):
    """`face_neighbour_average` reproduces the published normalised volume
    strain when given absolute strains (test above); given signed strains it
    must reproduce the current column."""
    volumes = keyed(analyse(scenario).volumes.copy(), "tetras")

    np.testing.assert_allclose(
        volumes.norm_volume_strain,
        face_neighbour_average(volumes, volumes.volume_strain),
        rtol=1e-9,
        atol=1e-9,
    )
