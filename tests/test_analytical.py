"""Checks against values that can be worked out by hand.

Area strain is (After area - Before area) / Before area, as defined in the
paper's SI. The mean strain of a triangle's three edges, which versions 1.x
reported under that name, is kept as `mean_edge_strain`.
"""

import numpy as np
import pytest

TOL = dict(rtol=0, atol=1e-9)
AREA_STRAINS = [
    "area_strain",
    "norm_area_strain",
    "mean_edge_strain",
    "norm_mean_edge_strain",
]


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
    for column in AREA_STRAINS:
        np.testing.assert_allclose(dm.areas_df[column], 0.0, **TOL)
    np.testing.assert_allclose(dm.volumes_df.volume_strain, 0.0, atol=1e-7)

    # ...whereas bounding-box strains respond to rotation alone
    assert dm.strains_df.x_strain.abs().max() > 0.01


def test_rotation_does_not_change_edge_measures_of_a_stretch(analyse):
    plain = analyse("uniaxial")
    rotated = analyse("uniaxial_rotation")

    for table, column, key in [
        ("edges_df", "euclidean_strain", "edges"),
        *[("areas_df", column, "triangles") for column in AREA_STRAINS],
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
    np.testing.assert_allclose(dm.areas_df.mean_edge_strain, 1.0, **TOL)
    np.testing.assert_allclose(dm.areas_df.norm_mean_edge_strain, 1.0, **TOL)
    # area goes from A to 4A
    np.testing.assert_allclose(dm.areas_df.area_strain, 3.0, **TOL)
    np.testing.assert_allclose(dm.areas_df.norm_area_strain, 3.0, **TOL)
    # volume goes from V to 8V
    np.testing.assert_allclose(dm.volumes_df.volume_strain, 7.0, **TOL)
    assert dm.volumes_df.Before.sum() == pytest.approx(1.0)


def test_area_strain_under_uniaxial_stretch(analyse):
    """A stretch by s along x scales the area of a triangle whose unit normal
    is (nx, ny, nz) by sqrt(nx^2 + s^2 (ny^2 + nz^2))."""
    dm = analyse("uniaxial")
    areas = dm.areas_df
    s = 1.1

    before = dm.array("Before")[np.array(list(areas.triangles))]
    normal = np.cross(before[:, 1] - before[:, 0], before[:, 2] - before[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    ratio = np.sqrt(normal[:, 0] ** 2 + s**2 * (normal[:, 1:] ** 2).sum(axis=1))

    np.testing.assert_allclose(areas.After / areas.Before, ratio, rtol=1e-9)
    np.testing.assert_allclose(areas.area_strain, ratio - 1, **TOL)
    # between 0 (triangle facing x) and 10% (triangle containing the x axis)
    assert areas.area_strain.between(-1e-12, 0.1 + 1e-12).all()
    assert areas.norm_area_strain.between(-1e-12, 0.1 + 1e-12).all()
    # and it is not the same thing as the mean edge strain
    assert (areas.area_strain - areas.mean_edge_strain).abs().max() > 0.01


def test_normalised_area_strain_is_area_change_of_the_neighbourhood(analyse):
    """Weighting by Before area makes the normalised strain equal to the
    strain of the summed area of a triangle and its edge-sharing neighbours."""
    areas = analyse("random").areas_df
    triangles = [frozenset(t) for t in areas.triangles]

    expected = []
    for tri in triangles:
        group = np.array([len(tri & other) >= 2 for other in triangles])
        before, after = areas.Before[group].sum(), areas.After[group].sum()
        expected.append((after - before) / before)

    np.testing.assert_allclose(areas.norm_area_strain, expected, **TOL)


def test_volume_strain_is_signed(analyse):
    volumes = analyse("random").volumes_df

    np.testing.assert_allclose(
        volumes.volume_strain, (volumes.After - volumes.Before) / volumes.Before, **TOL
    )
    assert (volumes.volume_strain < 0).any()
    assert (volumes.volume_strain > 0).any()


def test_uniform_stretch_gives_uniform_volume_strain(analyse):
    volumes = analyse("uniaxial").volumes_df

    np.testing.assert_allclose(volumes.volume_strain, 0.1, atol=1e-7)
    np.testing.assert_allclose(volumes.norm_volume_strain, 0.1, atol=1e-7)
