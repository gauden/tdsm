"""Displacement and strain measures, one table per kind of mesh element.

Every function takes the cell positions before and after as arrays with one
row per cell and columns x, y, z. Row i describes the same cell in both.
"""

import numpy as np
import pandas as pd
from scipy.sparse import csr_array

from tdsm.mesh import Mesh, as_tuples

AXES = ("x", "y", "z")
SHEETS = ("Before", "After")
SHEAR_PAIRS = (("x", "y"), ("z", "y"), ("z", "x"))


def _strain(before: np.ndarray, after: np.ndarray) -> np.ndarray:
    """(after - before) / before; infinite or NaN where `before` is zero."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return (after - before) / before


def neighbour_average(
    values: np.ndarray,
    weights: np.ndarray,
    neighbours: csr_array,
    *,
    skip_nan: bool = False,
) -> np.ndarray:
    """Weighted average of `values` over each shape's neighbourhood.

    `neighbours` is true where two shapes are neighbours, and includes each
    shape itself. With `skip_nan`, undefined values are left out of the sum;
    otherwise they make the average of every neighbourhood they belong to
    undefined.
    """
    weighted = values * weights
    if skip_nan:
        weighted = np.where(np.isnan(weighted), 0.0, weighted)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (neighbours @ weighted) / (neighbours @ weights)


def _labelled(column: str, shapes: np.ndarray) -> pd.DataFrame:
    table = pd.DataFrame({column: pd.Series(as_tuples(shapes), dtype=object)})
    return table.rename_axis("idx")


def displacement(
    before: np.ndarray, after: np.ndarray, *, relative_to: str, index: pd.Index
) -> pd.DataFrame:
    """Movement of each cell once both sets of positions have been centred.

    `relative_to` is "origin", which centres each set on the cell that was
    nearest the origin before, or "mean", which centres each set on its mean
    position.
    """
    if relative_to == "origin":
        anchor = np.argmin(np.linalg.norm(before, axis=1))
        centres = before[anchor], after[anchor]
    elif relative_to == "mean":
        centres = before.mean(axis=0), after.mean(axis=0)
    else:
        raise ValueError("relative_to must be 'origin' or 'mean'")

    columns: dict[str, np.ndarray] = {}
    centred = []
    for sheet, positions, centre in zip(SHEETS, (before, after), centres, strict=True):
        centred.append(positions - centre)
        for i, axis in enumerate(AXES):
            columns[f"{axis}_{sheet}"] = positions[:, i]
        for i, axis in enumerate(AXES):
            columns[f"{axis}_{sheet}_centred"] = centred[-1][:, i]
    for i, axis in enumerate(AXES):
        columns[f"{axis}_displacement"] = centred[1][:, i] - centred[0][:, i]
    return pd.DataFrame(columns, index=index)


def edge_table(mesh: Mesh, before: np.ndarray, after: np.ndarray) -> pd.DataFrame:
    """Length of each edge before and after, and its strain."""
    start, end = mesh.edges[:, 0], mesh.edges[:, 1]
    table = pd.DataFrame({"vertex_start": start, "vertex_end": end})
    table["edges"] = _labelled("edges", mesh.edges)["edges"]
    for sheet, positions in zip(SHEETS, (before, after), strict=True):
        table[f"euclid_{sheet}"] = np.linalg.norm(
            positions[start] - positions[end], axis=1
        )
    table["euclidean_strain"] = _strain(
        table.euclid_Before.to_numpy(), table.euclid_After.to_numpy()
    )
    return table.rename_axis("idx")


def triangle_areas(mesh: Mesh, positions: np.ndarray) -> np.ndarray:
    a, b, c = (positions[mesh.triangles[:, i]] for i in range(3))
    return 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)


def area_table(
    mesh: Mesh, before: np.ndarray, after: np.ndarray, edge_strain: np.ndarray
) -> pd.DataFrame:
    """Area of each triangle before and after, with two strain measures.

    `area_strain` is the change in area over the area before.
    `mean_edge_strain` is the mean strain of the triangle's three edges. The
    `norm_` columns average each over the triangle and those sharing an edge
    with it, weighted by area before.
    """
    table = _labelled("triangles", mesh.triangles)
    table["Before"] = triangle_areas(mesh, before)
    table["After"] = triangle_areas(mesh, after)
    weights = table.Before.to_numpy()

    def normalised(values: np.ndarray) -> np.ndarray:
        return neighbour_average(
            values, weights, mesh.triangle_neighbours, skip_nan=True
        )

    area_strain = _strain(weights, table.After.to_numpy())
    mean_edge_strain = edge_strain[mesh.triangle_edges].mean(axis=1)
    table["area_strain"] = area_strain
    table["norm_area_strain"] = normalised(area_strain)
    table["mean_edge_strain"] = mean_edge_strain
    table["norm_mean_edge_strain"] = normalised(mean_edge_strain)
    return table


def length_table(mesh: Mesh, before: np.ndarray, after: np.ndarray) -> pd.DataFrame:
    """Centroid and axis-aligned bounding box of each triangle, before and
    after. The `diff` columns are the extents of the box."""
    table = _labelled("triangles", mesh.triangles)
    for sheet, positions in zip(SHEETS, (before, after), strict=True):
        corners = positions[mesh.triangles]
        lowest, highest = corners.min(axis=1), corners.max(axis=1)
        parts = {
            "centroid": corners.mean(axis=1),
            "max": highest,
            "min": lowest,
            "diff": highest - lowest,
        }
        for name, values in parts.items():
            for i, axis in enumerate(AXES):
                table[f"{axis}_{name}_{sheet}"] = values[:, i]
    return table


def strain_table(mesh: Mesh, lengths: pd.DataFrame) -> pd.DataFrame:
    """Normal strain of each triangle's bounding box along x, y and z.

    The `norm_` columns average each strain over the triangle and those
    sharing an edge with it, weighted by extent before in that direction.
    """
    table = _labelled("triangles", mesh.triangles)
    normalised = {}
    for axis in AXES:
        extent_before = lengths[f"{axis}_diff_Before"].to_numpy()
        strain = _strain(extent_before, lengths[f"{axis}_diff_After"].to_numpy())
        table[f"{axis}_strain"] = strain
        normalised[f"norm_{axis}_strain"] = neighbour_average(
            strain, extent_before, mesh.triangle_neighbours
        )
    return table.assign(**normalised)


def shear_table(
    mesh: Mesh, lengths: pd.DataFrame, area_before: np.ndarray
) -> pd.DataFrame:
    """Change in the angle of each triangle's bounding box, in radians, for
    each pair of axes.

    The `_norm` columns average each shear over the triangle and those
    sharing an edge with it, weighted by area before.
    """

    def angle(u: str, v: str, sheet: str) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = (
                lengths[f"{u}_diff_{sheet}"].to_numpy()
                / lengths[f"{v}_diff_{sheet}"].to_numpy()
            )
        return np.arctan(ratio)

    table = _labelled("triangles", mesh.triangles)
    for u, v in SHEAR_PAIRS:
        table[f"{u}_{v}_shear"] = angle(u, v, "After") - angle(u, v, "Before")
    table["area"] = area_before
    for u, v in SHEAR_PAIRS:
        table[f"{u}_{v}_shear_norm"] = neighbour_average(
            table[f"{u}_{v}_shear"].to_numpy(), area_before, mesh.triangle_neighbours
        )
    return table


def tetra_volumes(mesh: Mesh, positions: np.ndarray) -> np.ndarray:
    a, b, c, d = (positions[mesh.tetras[:, i]] for i in range(4))
    return np.abs(np.einsum("ij,ij->i", a - d, np.cross(b - d, c - d))) / 6


def volume_table(mesh: Mesh, before: np.ndarray, after: np.ndarray) -> pd.DataFrame:
    """Volume of each tetrahedron before and after, and its strain.

    `norm_volume_strain` averages the strain over the tetrahedron and those
    sharing a face with it, weighted by volume before.
    """
    table = _labelled("tetras", mesh.tetras)
    table["Before"] = tetra_volumes(mesh, before)
    table["After"] = tetra_volumes(mesh, after)
    weights = table.Before.to_numpy()
    strain = _strain(weights, table.After.to_numpy())
    table["volume_strain"] = strain
    table["norm_volume_strain"] = neighbour_average(
        strain, weights, mesh.tetra_neighbours, skip_nan=True
    )
    return table
