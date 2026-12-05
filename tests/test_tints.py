"""Strain colours for triangles, and the flat heat map."""

import json

import numpy as np
import pytest
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image

from tdsm import plotting, web
from tdsm.geometry import (
    PlotOptions,
    colour_limit,
    geometry,
    heat_map,
    tint_label,
    triangle_values,
)


def test_area_and_edge_values_are_the_table_columns(analyse):
    areas = analyse("random").areas

    for data, column in [("area", "area_strain"), ("edge", "mean_edge_strain")]:
        raw = triangle_values(analyse("random"), data, normalised=False)
        smooth = triangle_values(analyse("random"), data, normalised=True)
        np.testing.assert_array_equal(raw, areas[column])
        np.testing.assert_array_equal(smooth, areas[f"norm_{column}"])


def test_volume_value_is_the_mean_over_the_tetrahedra_sharing_a_face(analyse):
    analysis = analyse("random")
    strain = dict(
        zip(analysis.volumes.tetras, analysis.volumes.volume_strain, strict=True)
    )

    expected = []
    for triangle in analysis.areas.triangles:
        owners = [v for tetra, v in strain.items() if set(triangle) <= set(tetra)]
        assert len(owners) in (1, 2)  # on the surface, or between two tetrahedra
        expected.append(np.mean(owners))

    np.testing.assert_allclose(
        triangle_values(analysis, "volume", normalised=False), expected
    )


def test_uniform_stretch_gives_every_triangle_the_same_volume_colour(analyse):
    values = triangle_values(analyse("uniaxial"), "volume")

    np.testing.assert_allclose(values, 0.1, atol=1e-7)


def test_unknown_settings_are_rejected(analyse):
    with pytest.raises(ValueError, match="Tint data"):
        PlotOptions(tint_data="shear")
    with pytest.raises(ValueError, match="Palette"):
        PlotOptions(palette="rainbow")


def test_colour_limit():
    values = np.concatenate([np.linspace(-0.1, 0.1, 99), [50.0, np.nan, np.inf]])

    # one extreme value in a hundred does not set the scale
    assert colour_limit(values) == pytest.approx(0.1, abs=0.01)
    assert colour_limit(np.array([0.0, 0.0])) == 1.0
    assert colour_limit(np.array([np.nan])) == 1.0


def test_tinted_geometry_leaves_out_undefined_triangles(analyse):
    analysis = analyse("random")
    options = PlotOptions(tint=True, tint_data="area", sheet="After")

    shapes = geometry(analysis, options)

    assert shapes.faces.shape == (len(analysis.areas), 3, 3)
    np.testing.assert_array_equal(shapes.face_values, analysis.areas.norm_area_strain)
    np.testing.assert_array_equal(
        shapes.faces[0], analysis.positions("After")[list(analysis.areas.triangles[0])]
    )
    assert shapes.limit == colour_limit(shapes.face_values)
    assert geometry(analysis, PlotOptions(wireframe=True)).faces is None


def test_heat_map_of_uniform_stretch(analyse):
    analysis = analyse("uniaxial")
    options = PlotOptions(tint_data="volume", sheet="After")

    flat = heat_map(analysis, options, cells=50)

    assert flat.values.shape == (len(flat.y), len(flat.x))
    assert max(flat.values.shape) in (50, 51)
    inside = np.isfinite(flat.values)
    assert 0.3 < inside.mean() < 1.0  # blank outside the tissue
    np.testing.assert_allclose(flat.values[inside], 0.1, atol=1e-7)
    assert flat.limit == pytest.approx(0.1, abs=1e-6)
    assert flat.label == "Volume strain, normalised"

    centroids = analysis.lengths[["x_centroid_After", "y_centroid_After"]]
    assert flat.x[0] == pytest.approx(centroids.x_centroid_After.min())
    assert flat.y[0] == pytest.approx(centroids.y_centroid_After.min())


def test_heat_map_values_lie_within_the_triangle_values(analyse):
    analysis = analyse("random")
    options = PlotOptions(tint_data="edge", tint_normalised=False)

    flat = heat_map(analysis, options)
    values = triangle_values(analysis, "edge", normalised=False)

    assert tint_label(options) == "Mean edge strain"
    inside = flat.values[np.isfinite(flat.values)]
    assert values.min() - 1e-12 <= inside.min() and inside.max() <= values.max() + 1e-12


def test_matplotlib_plot_has_filled_triangles_and_a_colour_key(analyse):
    options = PlotOptions(tint=True, wireframe=True, palette="red-green")

    figure = plotting.draw(analyse("random"), options, Figure())

    scene, key = figure.axes
    assert any(isinstance(item, Poly3DCollection) for item in scene.collections)
    assert key.get_ylabel() == "Area strain, normalised"


def test_matplotlib_heat_map_is_saved_as_png(analyse, tmp_path):
    figure = plotting.draw_heat_map(analyse("random"), PlotOptions(), Figure())

    target = plotting.save_image(figure, tmp_path / "maps" / "area.gif")

    assert target == tmp_path / "maps" / "area.png"
    with Image.open(target) as image:
        assert image.format == "PNG" and image.width > 400
    assert figure.axes[0].get_title() == "Area strain, normalised (Before positions)"


def test_plotly_figure_with_tints(analyse):
    analysis = analyse("cube")  # every triangle has an area strain of 3
    options = PlotOptions(tint=True, tint_normalised=False)

    figure = web.plotly_figure(analysis, options)

    (fill,) = figure["data"]
    json.dumps(figure, allow_nan=False)
    assert fill["type"] == "mesh3d" and fill["intensitymode"] == "cell"
    assert len(fill["i"]) == len(fill["intensity"]) == len(analysis.areas)
    assert len(fill["x"]) == 3 * len(analysis.areas)
    assert fill["intensity"] == pytest.approx([3.0] * len(analysis.areas))
    assert (fill["cmin"], fill["cmax"]) == pytest.approx((-3.0, 3.0))
    assert (
        fill["colorscale"][0][1] == "#1b7837" and fill["colorscale"][2][1] == "#c51b7d"
    )


def test_plotly_heat_map(analyse):
    figure = web.plotly_heat_map(analyse("random"), PlotOptions(palette="red-green"))

    text = json.dumps(figure, allow_nan=False)  # gaps are null, not NaN
    (trace,) = json.loads(text)["data"]
    assert trace["type"] == "heatmap"
    assert len(trace["z"]) == len(trace["y"]) and len(trace["z"][0]) == len(trace["x"])
    assert None in trace["z"][0] or None in trace["z"][-1]
    assert trace["zmin"] == -trace["zmax"]
    assert trace["colorscale"][2][1] == "#d7191c"
