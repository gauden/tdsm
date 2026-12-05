"""The Delaunay mesh and the relations between its elements."""

from dataclasses import dataclass
from functools import cached_property
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.sparse import csr_array
from scipy.spatial import Delaunay, QhullError

type IntArray = np.ndarray[tuple[int, int], np.dtype[np.intp]]


def _faces(shapes: IntArray) -> tuple[IntArray, IntArray]:
    """Split shapes into their faces: tetrahedra into triangles, or triangles
    into edges.

    `shapes` holds one shape per row, as sorted vertex indices. Returns the
    unique faces, sorted, and for each shape the row numbers of its faces.
    """
    n_shapes, size = shapes.shape
    corners = list(combinations(range(size), size - 1))
    every_face = shapes[:, corners].reshape(-1, size - 1)
    faces, inverse = np.unique(every_face, axis=0, return_inverse=True)
    return faces, inverse.reshape(n_shapes, len(corners))


def _sharing(members: IntArray, n_members: int) -> csr_array:
    """Boolean matrix that is true where two shapes have a member in common.

    `members` holds, for each shape, the row numbers of its faces. Every shape
    shares its members with itself, so the diagonal is true.
    """
    n_shapes, per_shape = members.shape
    rows = np.repeat(np.arange(n_shapes), per_shape)
    incidence = csr_array(
        (np.ones(rows.size, dtype=np.int32), (rows, members.ravel())),
        shape=(n_shapes, n_members),
    )
    return (incidence @ incidence.T).astype(bool)


def as_tuples(shapes: IntArray) -> list[tuple[int, ...]]:
    """Rows of vertex indices as tuples of plain ints, for use as labels."""
    return [tuple(row) for row in shapes.tolist()]


@dataclass(frozen=True, eq=False)
class Mesh:
    """Tetrahedra, triangles and edges of a triangulation.

    Each array holds one shape per row, as vertex indices in ascending order,
    and the rows are in lexicographic order.
    """

    tetras: IntArray
    triangles: IntArray
    edges: IntArray
    tetra_triangles: IntArray
    """The four triangles of each tetrahedron, as rows of `triangles`."""
    triangle_edges: IntArray
    """The three edges of each triangle, as rows of `edges`."""

    @classmethod
    def from_points(cls, points: np.ndarray) -> Mesh:
        """Build the 3D Delaunay triangulation of `points`."""
        try:
            simplices = Delaunay(points).simplices
        except (QhullError, ValueError) as error:
            raise ValueError(
                "The points could not be triangulated. At least five points "
                "that do not all lie in one plane are needed."
            ) from error
        tetras = np.unique(np.sort(simplices, axis=1), axis=0)
        triangles, tetra_triangles = _faces(tetras)
        edges, triangle_edges = _faces(triangles)
        return cls(tetras, triangles, edges, tetra_triangles, triangle_edges)

    @cached_property
    def triangle_neighbours(self) -> csr_array:
        """True where two triangles share an edge (or are the same)."""
        return _sharing(self.triangle_edges, len(self.edges))

    @cached_property
    def tetra_neighbours(self) -> csr_array:
        """True where two tetrahedra share a face (or are the same)."""
        return _sharing(self.tetra_triangles, len(self.triangles))

    def mapping(self) -> pd.DataFrame:
        """Table linking every tetrahedron to its triangles, their edges and
        their vertices."""
        triangle_rows = self.tetra_triangles.ravel()
        edge_rows = self.triangle_edges[triangle_rows].ravel()
        vertices = self.edges[edge_rows].ravel()

        tetra_labels = np.repeat(np.arange(len(self.tetras)), 4 * 3 * 2)
        triangle_labels = np.repeat(triangle_rows, 3 * 2)
        edge_labels = np.repeat(edge_rows, 2)

        def labels(shapes: IntArray, rows: np.ndarray) -> pd.Series:
            tuples = pd.Series(as_tuples(shapes), dtype=object)
            return tuples.iloc[rows].reset_index(drop=True)

        return pd.DataFrame(
            {
                "tetras": labels(self.tetras, tetra_labels),
                "triangles": labels(self.triangles, triangle_labels),
                "edges": labels(self.edges, edge_labels),
                "vertices": pd.Series([(v,) for v in vertices.tolist()], dtype=object),
            }
        ).rename_axis("idx")
