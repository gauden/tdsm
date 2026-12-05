"""Run every measure on one pair of Before/After positions."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from tdsm import measures
from tdsm.mesh import Mesh
from tdsm.workbook import read_workbook


@dataclass(frozen=True, eq=False)
class Analysis:
    """The input positions, the mesh built on them, and the result tables."""

    before: pd.DataFrame
    after: pd.DataFrame
    mesh: Mesh
    strain: pd.DataFrame
    shear: pd.DataFrame
    lengths: pd.DataFrame
    edges: pd.DataFrame
    areas: pd.DataFrame
    volumes: pd.DataFrame
    displacement_origin: pd.DataFrame
    displacement_mean: pd.DataFrame

    def positions(self, sheet: str) -> np.ndarray:
        """Cell positions in the named sheet, as an (n, 3) array."""
        if sheet not in measures.SHEETS:
            raise ValueError(f"sheet must be one of {measures.SHEETS}, not {sheet!r}")
        return (self.before if sheet == "Before" else self.after).to_numpy()

    def tables(self) -> dict[str, pd.DataFrame]:
        """Every table, keyed by its sheet name in the results workbook."""
        return {
            "Before": self.before,
            "After": self.after,
            "Strain": self.strain,
            "Shear": self.shear,
            "Lengths": self.lengths,
            "Edges": self.edges,
            "Areas": self.areas,
            "Volumes": self.volumes,
            "Displacement_Origin": self.displacement_origin,
            "Displacement_Mean": self.displacement_mean,
            "Mapping": self.mesh.mapping(),
        }


def analyse(before: pd.DataFrame, after: pd.DataFrame) -> Analysis:
    """Analyse matched cell positions.

    `before` and `after` have columns x, y, z and the same index of cell ids,
    in the same order. The mesh is the 3D Delaunay triangulation of `before`;
    the same connections are applied to `after`.
    """
    if not before.index.equals(after.index):
        raise ValueError("before and after must list the same cells in the same order")
    b, a = before.to_numpy(dtype=float), after.to_numpy(dtype=float)
    mesh = Mesh.from_points(b)

    edges = measures.edge_table(mesh, b, a)
    areas = measures.area_table(mesh, b, a, edges.euclidean_strain.to_numpy())
    lengths = measures.length_table(mesh, b, a)
    return Analysis(
        before=before,
        after=after,
        mesh=mesh,
        strain=measures.strain_table(mesh, lengths),
        shear=measures.shear_table(mesh, lengths, areas.Before.to_numpy()),
        lengths=lengths,
        edges=edges,
        areas=areas,
        volumes=measures.volume_table(mesh, b, a),
        displacement_origin=measures.displacement(
            b, a, relative_to="origin", index=before.index
        ),
        displacement_mean=measures.displacement(
            b, a, relative_to="mean", index=before.index
        ),
    )


def analyse_workbook(path: str | Path) -> Analysis:
    """Read the Before and After sheets of a workbook and analyse them."""
    before, after = read_workbook(path)
    return analyse(before, after)
