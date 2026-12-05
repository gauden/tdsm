"""The points and lines of a plot, independent of what draws them.

This module needs only numpy, so that it can be used where Matplotlib is not
available, such as in the browser.
"""

from dataclasses import dataclass

import numpy as np

from tdsm.analysis import Analysis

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
