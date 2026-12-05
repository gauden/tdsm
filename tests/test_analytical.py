"""Checks against values that can be worked out by hand.

These describe what version 1.x computes, including the property recorded in
the README that the "area strain" columns hold the mean strain of a
triangle's three edges.
"""

import numpy as np
import pytest

TOL = dict(rtol=0, atol=1e-9)


def test_uniaxial_stretch_gives_uniform_x_strain(analyse):
    dm = analyse("uniaxial")
    strains = dm.strains_df

    np.testing.assert_allclose(strains.x_strain, 0.1, **TOL)
    np.testing.assert_allclose(strains.norm_x_strain, 0.1, **TOL)
    np.testing.assert_allclose(strains[["y_strain", "z_strain"]], 0.0, **TOL)

    # an edge lengthens by between 0 (perpendicular to x) and 10% (along x)
    edge_strain = dm.edges_df.euclidean_strain
    assert edge_strain.between(-1e-12, 0.1 + 1e-12).all()


def test_uniaxial_displacement_is_relative_to_point_nearest_origin(analyse):
    dm = analyse("uniaxial")
    disp = dm.displace_df_orig

    origin_x = disp.x_Before.iloc[0]  # fixture pins point 1 at (1, 1, 1)
    expected = 0.1 * (disp.x_Before - origin_x)
    np.testing.assert_allclose(disp.x_displacement, expected, **TOL)
    np.testing.assert_allclose(
        disp[["y_displacement", "z_displacement"]], 0.0, **TOL
    )


def test_rotation_leaves_edge_based_measures_at_zero(analyse):
    dm = analyse("rotation")

    np.testing.assert_allclose(dm.edges_df.euclidean_strain, 0.0, **TOL)
    np.testing.assert_allclose(dm.areas_df.mean_area_strain, 0.0, **TOL)
    np.testing.assert_allclose(dm.areas_df.norm_area_strain, 0.0, **TOL)
    np.testing.assert_allclose(dm.volumes_df.volume_strain, 0.0, atol=1e-7)

    # ...whereas bounding-box strains respond to rotation alone
    assert dm.strains_df.x_strain.abs().max() > 0.01


def test_rotation_does_not_change_edge_measures_of_a_stretch(analyse):
    plain = analyse("uniaxial")
    rotated = analyse("uniaxial_rotation")

    for table, column, key in [
        ("edges_df", "euclidean_strain", "edges"),
        ("areas_df", "mean_area_strain", "triangles"),
        ("areas_df", "norm_area_strain", "triangles"),
    ]:
        a = getattr(plain, table).set_index(key)[column].sort_index()
        b = getattr(rotated, table).set_index(key)[column].sort_index()
        np.testing.assert_allclose(a.to_numpy(), b.to_numpy(), atol=1e-9)


def test_cube_doubling_in_size(analyse):
    dm = analyse("cube")

    # every length doubles: strain 1 wherever the bounding box has extent
    strains = dm.strains_df[["x_strain", "y_strain", "z_strain"]].to_numpy()
    defined = ~np.isnan(strains)
    assert defined.any()
    np.testing.assert_allclose(strains[defined], 1.0, **TOL)

    np.testing.assert_allclose(dm.edges_df.euclidean_strain, 1.0, **TOL)
    np.testing.assert_allclose(dm.areas_df.mean_area_strain, 1.0, **TOL)
    # volume goes from V to 8V
    np.testing.assert_allclose(dm.volumes_df.volume_strain, 7.0, **TOL)
    assert dm.volumes_df.Before.sum() == pytest.approx(1.0)
