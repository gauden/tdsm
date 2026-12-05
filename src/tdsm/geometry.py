"""The points, lines and colours of a plot, independent of what draws them.

This module needs only numpy and scipy, so that it can be used where
Matplotlib is not available, such as in the browser.
"""

from dataclasses import dataclass

import numpy as np
from scipy.interpolate import griddata

from tdsm.analysis import Analysis

ARROW_DATA = ("orig", "means", "strains")

# strain to colour triangles by -> its name
TINT_DATA = {
    "area": "Area strain",
    "edge": "Mean edge strain",
    "volume": "Volume strain",
}

# name -> colours for compression, no change and expansion
# The first is the default: it can be read with red-green colour blindness.
# Red-green is the pairing used in the paper.
PALETTES = {
    "magenta-green": ("#1b7837", "#ffffff", "#c51b7d"),
    "red-green": ("#1a9641", "#ffffff", "#d7191c"),
}
DEFAULT_PALETTE = "magenta-green"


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
    tint: bool = False
    """Fill each triangle with a colour for its strain."""
    tint_data: str = "area"
    """The strain shown by the fill and by the heat map; a key of TINT_DATA."""
    tint_normalised: bool = True
    """Use the neighbour-averaged values rather than the raw ones."""
    palette: str = DEFAULT_PALETTE

    def __post_init__(self) -> None:
        if self.tint_data not in TINT_DATA:
            raise ValueError(f"Tint data must be one of {tuple(TINT_DATA)}.")
        if self.palette not in PALETTES:
            raise ValueError(f"Palette must be one of {tuple(PALETTES)}.")
        if self.quiver and self.quiver_data == "strains" and self.field is None:
            raise ValueError("The size of the field is needed to draw strains.")
        if self.quiver_data not in ARROW_DATA:
            raise ValueError(f"Arrow data must be one of {ARROW_DATA}.")


def triangle_values(
    analysis: Analysis, data: str = "area", normalised: bool = True
) -> np.ndarray:
    """One strain value for each triangle of the mesh.

    "area" and "edge" are the triangle's own area strain and mean edge
    strain. "volume" is the mean volume strain of the one or two tetrahedra
    that the triangle is a face of.
    """
    prefix = "norm_" if normalised else ""
    if data == "area":
        return analysis.areas[f"{prefix}area_strain"].to_numpy()
    if data == "edge":
        return analysis.areas[f"{prefix}mean_edge_strain"].to_numpy()
    if data != "volume":
        raise ValueError(f"Tint data must be one of {tuple(TINT_DATA)}.")
    strain = analysis.volumes[f"{prefix}volume_strain"].to_numpy()
    faces = analysis.mesh.tetra_triangles
    per_face = np.repeat(strain, faces.shape[1])
    defined = np.isfinite(per_face)
    count = len(analysis.mesh.triangles)
    total = np.bincount(faces.ravel()[defined], per_face[defined], minlength=count)
    number = np.bincount(faces.ravel()[defined], minlength=count)
    with np.errstate(invalid="ignore"):
        return total / number


def colour_limit(values: np.ndarray) -> float:
    """The strain shown in full colour: values from minus this to plus this
    span the palette, and anything beyond is drawn in the end colour.

    It is the 98th percentile of the sizes of the values, so that a few
    extreme triangles do not wash out the rest.
    """
    sizes = np.abs(values[np.isfinite(values)])
    limit = float(np.percentile(sizes, 98)) if sizes.size else 0.0
    return limit if limit > 0 else 1.0


def tint_label(options: PlotOptions) -> str:
    """Name of the tinted measure, for a colour key."""
    name = TINT_DATA[options.tint_data]
    return f"{name}, normalised" if options.tint_normalised else name


def mesh_points(analysis: Analysis, options: PlotOptions) -> np.ndarray:
    """Positions at which the mesh is drawn."""
    if options.quiver_data == "orig" and options.sheet == "Before":
        # move the mesh with the cell nearest the origin, so that it sits
        # at the tails of the arrows
        tips, components = arrows(analysis, "orig")
        return tips - components
    return analysis.positions(options.sheet)


@dataclass(frozen=True, eq=False)
class Geometry:
    """The points, lines and filled triangles of a plot."""

    tips: np.ndarray | None
    """Where each arrow ends, one row per arrow; None without arrows."""
    components: np.ndarray | None
    """The x, y, z components of each arrow, before scaling."""
    segments: np.ndarray | None
    """The two ends of each edge of the mesh; None without a wireframe."""
    faces: np.ndarray | None = None
    """The three corners of each tinted triangle; None without tints.
    Triangles whose strain is undefined are left out."""
    face_values: np.ndarray | None = None
    """The strain of each tinted triangle."""
    limit: float = 1.0
    """The strain drawn in full colour; see `colour_limit`."""


def geometry(analysis: Analysis, options: PlotOptions) -> Geometry:
    """Work out the arrows, wireframe and tints that `options` asks for."""
    tips = components = segments = faces = values = None
    limit = 1.0
    if options.quiver:
        tips, components = arrows(analysis, options.quiver_data, options.field)
        if options.masking:
            rng = np.random.default_rng(options.seed)
            chosen = rng.permutation(len(tips))[: options.masking]
            tips, components = tips[chosen], components[chosen]
    if options.wireframe:
        segments = mesh_points(analysis, options)[analysis.mesh.edges]
    if options.tint:
        every = triangle_values(analysis, options.tint_data, options.tint_normalised)
        limit = colour_limit(every)
        defined = np.isfinite(every)
        faces = mesh_points(analysis, options)[analysis.mesh.triangles[defined]]
        values = every[defined]
    return Geometry(tips, components, segments, faces, values, limit)


@dataclass(frozen=True, eq=False)
class HeatMap:
    """A flat map of strain over the x-y plane."""

    x: np.ndarray
    """Positions of the columns of `values`."""
    y: np.ndarray
    """Positions of the rows of `values`."""
    values: np.ndarray
    """Strain at each (y, x); NaN outside the tissue."""
    limit: float
    """The strain drawn in full colour; see `colour_limit`."""
    label: str


def heat_map(analysis: Analysis, options: PlotOptions, cells: int = 200) -> HeatMap:
    """Strain interpolated over the x-y positions of the triangle centroids.

    Each triangle contributes its strain at the x, y position of its
    centroid in `options.sheet`; depth is ignored. Values between centroids
    are interpolated linearly, as in the heat maps of the paper. The longer
    side of the map has `cells` cells.
    """
    values = triangle_values(analysis, options.tint_data, options.tint_normalised)
    centroids = analysis.lengths[
        [f"{axis}_centroid_{options.sheet}" for axis in "xy"]
    ].to_numpy()
    defined = np.isfinite(values)
    centroids, values = centroids[defined], values[defined]

    low, high = centroids.min(axis=0), centroids.max(axis=0)
    step = (high - low).max() / cells
    x = np.arange(low[0], high[0] + step / 2, step)
    y = np.arange(low[1], high[1] + step / 2, step)
    grid = griddata(centroids, values, tuple(np.meshgrid(x, y)), method="linear")
    return HeatMap(x, y, grid, colour_limit(values), tint_label(options))
