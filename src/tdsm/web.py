"""What the browser app shows, as plain data.

Nothing here touches the browser, so it is tested like the rest of the
package. The page in `web/` calls these functions and puts the results on
screen.
"""

import html
import zipfile
from io import BytesIO

import numpy as np
import pandas as pd

from tdsm.analysis import Analysis
from tdsm.geometry import PALETTES, PlotOptions, geometry, heat_map, tint_label
from tdsm.report import typst_report
from tdsm.workbook import write_results

VERSION = "2.4.0"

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


def _colour_scale(palette: str) -> list[list[float | str]]:
    low, middle, high = PALETTES[palette]
    return [[0.0, low], [0.5, middle], [1.0, high]]


def _numbers(values: np.ndarray) -> list:
    """Nested lists with None wherever a value is not a finite number."""
    return np.where(np.isfinite(values), values, None).tolist()


def plotly_figure(analysis: Analysis, options: PlotOptions) -> dict:
    """A Plotly figure, as JSON-ready data, of the arrows and mesh that
    `options` asks for. Each arrow ends at its tip, as in the Matplotlib
    plot."""
    shapes = geometry(analysis, options)
    traces = []
    if shapes.faces is not None:
        corners = shapes.faces.reshape(-1, 3)
        first = np.arange(0, len(corners), 3)
        traces.append(
            {
                "type": "mesh3d",
                "name": "Strain",
                "x": corners[:, 0].tolist(),
                "y": corners[:, 1].tolist(),
                "z": corners[:, 2].tolist(),
                "i": first.tolist(),
                "j": (first + 1).tolist(),
                "k": (first + 2).tolist(),
                "intensity": shapes.face_values.tolist(),
                "intensitymode": "cell",
                "colorscale": _colour_scale(options.palette),
                "cmin": -shapes.limit,
                "cmax": shapes.limit,
                "opacity": 0.45,
                "flatshading": True,
                "hoverinfo": "skip",
                "colorbar": {"title": {"text": tint_label(options), "side": "right"}},
            }
        )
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


def plotly_heat_map(analysis: Analysis, options: PlotOptions) -> dict:
    """A Plotly figure of the flat heat map of strain over the x-y plane."""
    flat = heat_map(analysis, options)
    trace = {
        "type": "heatmap",
        "x": flat.x.tolist(),
        "y": flat.y.tolist(),
        "z": _numbers(flat.values),
        "colorscale": _colour_scale(options.palette),
        "zmin": -flat.limit,
        "zmax": flat.limit,
        "hoverongaps": False,
        "colorbar": {"title": {"text": flat.label, "side": "right"}},
    }
    layout = {
        "margin": {"l": 60, "r": 10, "t": 40, "b": 50},
        "title": {"text": f"{flat.label} ({options.sheet} positions)"},
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
        "xaxis": {"title": {"text": "x"}, "constrain": "domain"},
        "yaxis": {"title": {"text": "y"}, "scaleanchor": "x", "constrain": "domain"},
    }
    return {"data": [trace], "layout": layout}


def table_html(
    frame: pd.DataFrame, *, index: bool = False, limit: int = 2000, digits: int = 4
) -> str:
    """An HTML table of `frame`, numbers to `digits` significant figures.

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
            text = "" if np.isnan(value) else f"{value:.{digits}g}"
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


def table_csv(frame: pd.DataFrame, *, index: bool = False) -> bytes:
    """`frame` as a CSV file, at full precision."""
    labels = frame.select_dtypes(object).columns
    text = frame.assign(**{c: frame[c].map(str) for c in labels}).to_csv(index=index)
    return text.encode("utf-8")


def report_zip(
    analysis: Analysis,
    *,
    name: str,
    options: PlotOptions,
    images: dict[str, tuple[str, bytes]] | None = None,
    digits: int = 4,
) -> bytes:
    """A zip file holding a Typst report (`report.typ`) and its images.

    `images` maps the file name of each image to its caption and content.
    """
    images = images or {}
    report = typst_report(
        analysis,
        name=name,
        options=options,
        figures={file: caption for file, (caption, _) in images.items()},
        version=VERSION,
        digits=digits,
    )
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("report.typ", report)
        for file, (_, content) in images.items():
            archive.writestr(file, content)
        archive.writestr(
            "README.txt",
            "To make a PDF from this report:\n\n"
            "1. Install Typst: https://github.com/typst/typst#installation\n"
            "2. In this folder, run:  typst compile report.typ\n\n"
            "Or, with nothing to install, upload every file in this folder to a\n"
            "new project at https://typst.app and open report.typ there.\n",
        )
    return buffer.getvalue()
