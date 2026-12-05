"""What the browser app shows, as plain data.

Nothing here touches the browser, so it is tested like the rest of the
package. The page in `web/` calls these functions and puts the results on
screen.
"""

import html
from io import BytesIO

import numpy as np
import pandas as pd

from tdsm.analysis import Analysis
from tdsm.geometry import PlotOptions, geometry
from tdsm.workbook import write_results

VERSION = "2.3.1"

MESH_COLOUR = "#9aa0a6"
ARROW_COLOUR = "#3b5b92"

# tab title -> attribute of Analysis
TABLES = {
    "Areas": "areas",
    "Volumes": "volumes",
    "Edges": "edges",
    "Strain": "strain",
    "Shear": "shear",
    "Lengths": "lengths",
    "Displacement (origin)": "displacement_origin",
    "Displacement (mean)": "displacement_mean",
}


def _polyline(segments: np.ndarray) -> dict[str, list[float | None]]:
    """Coordinates of separate line segments as one broken line: the two ends
    of each segment, then a gap."""
    n = len(segments)
    points = np.full((n, 3, 3), np.nan)
    points[:, :2] = segments
    flat = points.reshape(-1, 3)
    return {
        axis: [None if np.isnan(v) else float(v) for v in flat[:, i]]
        for i, axis in enumerate("xyz")
    }


def plotly_figure(analysis: Analysis, options: PlotOptions) -> dict:
    """A Plotly figure, as JSON-ready data, of the arrows and mesh that
    `options` asks for. Each arrow ends at its tip, as in the Matplotlib
    plot."""
    shapes = geometry(analysis, options)
    traces = []
    if shapes.segments is not None:
        traces.append(
            {
                "type": "scatter3d",
                "mode": "lines",
                "name": "Mesh",
                "hoverinfo": "skip",
                "line": {"color": MESH_COLOUR, "width": 2},
                **_polyline(shapes.segments),
            }
        )
    if shapes.tips is not None:
        keep = np.isfinite(shapes.components).all(axis=1)
        tips = shapes.tips[keep]
        tails = tips - shapes.components[keep] * options.scale
        traces.append(
            {
                "type": "scatter3d",
                "mode": "lines",
                "name": "Arrows",
                "hoverinfo": "skip",
                "line": {"color": ARROW_COLOUR, "width": 5},
                **_polyline(np.stack([tails, tips], axis=1)),
            }
        )
        traces.append(
            {
                "type": "scatter3d",
                "mode": "markers",
                "name": "Arrow tips",
                "showlegend": False,
                "marker": {"color": ARROW_COLOUR, "size": 3},
                "x": tips[:, 0].tolist(),
                "y": tips[:, 1].tolist(),
                "z": tips[:, 2].tolist(),
            }
        )
    layout = {
        "margin": {"l": 0, "r": 0, "t": 0, "b": 0},
        "showlegend": False,
        "paper_bgcolor": "rgba(0,0,0,0)",
        "scene": {
            # every axis the same length on screen, as in the Matplotlib plot
            "aspectmode": "manual",
            "aspectratio": {"x": 1, "y": 1, "z": 1},
            "xaxis": {"title": {"text": "x"}},
            "yaxis": {"title": {"text": "y"}},
            "zaxis": {"title": {"text": "z"}},
        },
    }
    return {"data": traces, "layout": layout}


def table_html(frame: pd.DataFrame, *, index: bool = False, limit: int = 2000) -> str:
    """An HTML table of `frame`, numbers to 4 significant figures.

    At most `limit` rows are included; a note says so when rows are left out.
    """
    if index:
        frame = frame.reset_index()
    shown = frame.head(limit)
    numeric = set(shown.select_dtypes("number").columns)

    def cell(column: str, value: object) -> str:
        if column not in numeric:
            return f"<td>{html.escape(str(value))}</td>"
        if isinstance(value, float):
            text = "" if np.isnan(value) else f"{value:.4g}"
        else:
            text = str(value)
        return f'<td class="num">{text}</td>'

    head = "".join(f"<th>{html.escape(str(column))}</th>" for column in shown.columns)
    rows = (
        "<tr>"
        + "".join(cell(c, v) for c, v in zip(shown.columns, row, strict=True))
        + "</tr>"
        for row in shown.itertuples(index=False, name=None)
    )
    note = ""
    if len(frame) > limit:
        note = (
            f'<p class="note">Showing the first {limit:,} of {len(frame):,} rows. '
            "Download the results workbook for all of them.</p>"
        )
    return (
        f"{note}<table><thead><tr>{head}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
    )


def headline(analysis: Analysis) -> str:
    mesh = analysis.mesh
    return (
        f"{len(analysis.before):,} cells, {len(mesh.tetras):,} tetrahedra, "
        f"{len(mesh.triangles):,} triangles, {len(mesh.edges):,} edges"
    )


def results_bytes(analysis: Analysis) -> bytes:
    """The results workbook as the bytes of an .xlsx file."""
    buffer = BytesIO()
    write_results(analysis, buffer)
    return buffer.getvalue()
