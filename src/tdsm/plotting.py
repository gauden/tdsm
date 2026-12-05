"""3D plots of displacement and strain."""

from io import BytesIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from PIL import Image

from tdsm.analysis import Analysis
from tdsm.geometry import PlotOptions, geometry

WIREFRAME_COLOUR = "#020202"
ARROW_COLOUR = "#3b5b92"


def draw(
    analysis: Analysis, options: PlotOptions, figure: Figure | None = None
) -> Figure:
    """Draw arrows, the mesh as a wireframe, or both.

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

    return figure


def save_spin(figure: Figure, path: str | Path) -> Path:
    """Save an animated GIF of the plot turning through a full circle."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    (ax,) = figure.axes
    ax.set_box_aspect(None, zoom=1.25)

    frames = []
    for elevation in range(-180, 180, 10):
        ax.view_init(elev=elevation, azim=90)
        buffer = BytesIO()
        figure.savefig(buffer, format="png")
        frames.append(Image.open(buffer).convert("RGB"))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=100, loop=0)
    return path
