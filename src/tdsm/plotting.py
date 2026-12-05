"""3D plots of displacement and strain."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Line3DCollection
from PIL import Image

from tdsm.analysis import Analysis

WIREFRAME_COLOUR = "#020202"
ARROW_COLOUR = "#3b5b92"

ARROW_DATA = ("orig", "means", "strains")


def arrows(
    analysis: Analysis,
    data: str = "orig",
    field: tuple[float, float, float] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Tips and components of the arrows for one kind of data.

    "orig" and "means" give one arrow per cell: its displacement relative to
    the cell nearest the origin, or to the mean position, ending at the
    cell's position after. "strains" gives one arrow per triangle: its
    normalised x, y and z strains multiplied by the size of the microscope
    field, ending at the triangle's centroid after.
    """
    if data == "strains":
        if field is None:
            raise ValueError("the size of the field is needed to draw strains")
        tips = analysis.lengths[[f"{axis}_centroid_After" for axis in "xyz"]]
        strains = analysis.strain[[f"norm_{axis}_strain" for axis in "xyz"]]
        return tips.to_numpy(), strains.to_numpy() * np.asarray(field)
    if data == "orig":
        table = analysis.displacement_origin
    elif data == "means":
        table = analysis.displacement_mean
    else:
        raise ValueError(f"arrow data must be one of {ARROW_DATA}, not {data!r}")
    components = table[[f"{axis}_displacement" for axis in "xyz"]]
    return analysis.positions("After"), components.to_numpy()


@dataclass(frozen=True)
class PlotOptions:
    """What to draw. Shared by the command line and the interactive app."""

    sheet: str = "Before"
    """The sheet whose positions the wireframe is drawn at."""
    quiver: bool = False
    quiver_data: str = "orig"
    masking: int | None = None
    """Draw only this many arrows, chosen at random using `seed`."""
    scale: float = 1.0
    """Multiplies the length of the arrows."""
    seed: int = 1234
    wireframe: bool = False
    field: tuple[float, float, float] | None = None
    """Size of the microscope field; needed to draw strains."""

    def __post_init__(self) -> None:
        if self.quiver and self.quiver_data == "strains" and self.field is None:
            raise ValueError("The size of the field is needed to draw strains.")
        if self.quiver_data not in ARROW_DATA:
            raise ValueError(f"Arrow data must be one of {ARROW_DATA}.")


@dataclass(frozen=True, eq=False)
class Geometry:
    """The points and lines of a plot, independent of what draws them."""

    tips: np.ndarray | None
    """Where each arrow ends, one row per arrow; None without arrows."""
    components: np.ndarray | None
    """The x, y, z components of each arrow, before scaling."""
    segments: np.ndarray | None
    """The two ends of each edge of the mesh; None without a wireframe."""


def geometry(analysis: Analysis, options: PlotOptions) -> Geometry:
    """Work out the arrows and wireframe that `options` asks for."""
    tips = components = segments = None
    if options.quiver:
        tips, components = arrows(analysis, options.quiver_data, options.field)
        if options.masking:
            rng = np.random.default_rng(options.seed)
            chosen = rng.permutation(len(tips))[: options.masking]
            tips, components = tips[chosen], components[chosen]
    if options.wireframe:
        points = analysis.positions(options.sheet)
        if options.quiver_data == "orig" and options.sheet == "Before":
            # move the mesh with the cell nearest the origin, so that it sits
            # at the tails of the arrows
            all_tips, all_components = arrows(analysis, "orig")
            points = all_tips - all_components
        segments = points[analysis.mesh.edges]
    return Geometry(tips, components, segments)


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
