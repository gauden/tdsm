"""3D plots of displacement and strain."""

from io import BytesIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
from PIL import Image

from tdsm.analysis import Analysis
from tdsm.geometry import PALETTES, PlotOptions, geometry, heat_map, tint_label

WIREFRAME_COLOUR = "#020202"
ARROW_COLOUR = "#3b5b92"


def _colours(palette: str, limit: float) -> ScalarMappable:
    """Maps strain to colour: compression, white at zero, expansion."""
    colour_map = LinearSegmentedColormap.from_list(palette, PALETTES[palette])
    # nothing where there is no value
    colour_map = colour_map.with_extremes(bad="#00000000")
    return ScalarMappable(Normalize(-limit, limit), colour_map)


def draw(
    analysis: Analysis, options: PlotOptions, figure: Figure | None = None
) -> Figure:
    """Draw any of: arrows, the mesh as a wireframe, triangles filled with a
    colour for their strain.

    Without `figure`, a new pyplot figure is made, which `pyplot.show()` will
    display. Pass a `matplotlib.figure.Figure` to draw off-screen.
    """
    shapes = geometry(analysis, options)
    if figure is None:
        figure = plt.figure()
    ax = figure.add_subplot(projection="3d")
    for axis in "xyz":
        getattr(ax, f"set_{axis}label")(axis)
        getattr(ax, f"set_{axis}ticks")([])

    if shapes.tips is not None:
        ax.quiver(
            *shapes.tips.T,
            *shapes.components.T,
            length=options.scale,
            pivot="tip",
            lw=2,
            color=ARROW_COLOUR,
        )
        # the same range on every axis, centred on the arrow tips
        centre = shapes.tips.mean(axis=0)
        half_range = np.ptp(shapes.tips, axis=0).max() / 2
        for axis, middle in zip("xyz", centre, strict=True):
            getattr(ax, f"set_{axis}lim")(middle - half_range, middle + half_range)

    if shapes.segments is not None:
        ax.add_collection3d(
            Line3DCollection(shapes.segments, colors=WIREFRAME_COLOUR, alpha=0.3)
        )
        ax.auto_scale_xyz(*shapes.segments.reshape(-1, 3).T)

    if shapes.faces is not None:
        colours = _colours(options.palette, shapes.limit)
        ax.add_collection3d(
            Poly3DCollection(
                shapes.faces,
                facecolors=colours.to_rgba(shapes.face_values, alpha=0.3),
                edgecolors="none",
            )
        )
        ax.auto_scale_xyz(*shapes.faces.reshape(-1, 3).T)
        figure.colorbar(
            colours,
            ax=ax,
            label=tint_label(options),
            shrink=0.6,
            pad=0.1,
            extend="both",
        )

    return figure


def draw_heat_map(
    analysis: Analysis, options: PlotOptions, figure: Figure | None = None
) -> Figure:
    """Draw a flat map of strain over the x-y plane, as in the paper:
    expansion in one colour, compression in the other, white for no change.
    """
    flat = heat_map(analysis, options)
    if figure is None:
        figure = plt.figure()
    ax = figure.add_subplot()
    colours = _colours(options.palette, flat.limit)
    step = flat.x[1] - flat.x[0] if len(flat.x) > 1 else 1.0
    ax.imshow(
        flat.values,
        origin="lower",
        extent=(
            flat.x[0] - step / 2,
            flat.x[-1] + step / 2,
            flat.y[0] - step / 2,
            flat.y[-1] + step / 2,
        ),
        cmap=colours.cmap,
        norm=colours.norm,
        interpolation="nearest",
    )
    ax.set_aspect("equal")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title(f"{flat.label} ({options.sheet} positions)")
    figure.colorbar(colours, ax=ax, label=flat.label, extend="both")
    return figure


def save_image(figure: Figure, path: str | Path) -> Path:
    """Save a figure as a PNG image."""
    path = Path(path).with_suffix(".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, format="png", dpi=200, bbox_inches="tight")
    return path


def save_spin(figure: Figure, path: str | Path) -> Path:
    """Save an animated GIF of the plot turning through a full circle."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ax = figure.axes[0]  # a colour key, if there is one, comes after
    ax.set_box_aspect(None, zoom=1.25)

    frames = []
    for elevation in range(-180, 180, 10):
        ax.view_init(elev=elevation, azim=90)
        buffer = BytesIO()
        figure.savefig(buffer, format="png")
        frames.append(Image.open(buffer).convert("RGB"))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=100, loop=0)
    return path
