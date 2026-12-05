"""A report of an analysis in Typst markup, to be compiled to PDF.

Typst (https://typst.app) is a typesetting system. `typst_report` returns the
text of a `.typ` file; `typst compile report.typ` turns it into a PDF.
"""

import numpy as np

from tdsm import citation
from tdsm.analysis import Analysis
from tdsm.geometry import PlotOptions, tint_label
from tdsm.summary import summarise

DOI = citation.DOI

_SPECIAL = str.maketrans({c: f"\\{c}" for c in "\\#$*_@<>[]`~=-+/"})


def escape(text: object) -> str:
    """Text that Typst will print as written, with no markup taking effect."""
    return str(text).translate(_SPECIAL)


def number(value: float, digits: int = 4) -> str:
    """A number for a table cell: a dash if undefined, a true minus sign."""
    if not np.isfinite(value):
        return "–"
    return f"{value:.{digits}g}".replace("-", "−")


def typst_report(
    analysis: Analysis,
    *,
    name: str,
    options: PlotOptions,
    figures: dict[str, str] | None = None,
    version: str = "",
    digits: int = 4,
) -> str:
    """The text of a Typst file reporting on `analysis`.

    `name` is the name of the workbook. `figures` maps the file name of each
    image to its caption; the images must be beside the `.typ` file when it
    is compiled. `options` records which strain the figures show.
    """
    mesh = analysis.mesh
    summary = summarise(analysis).drop(columns="spread")
    columns = ["Measure", "Per", "n", "Mean", "SD", "Min", "Median", "Max"]

    cells = []
    for row in summary.itertuples(index=False):
        measure, per, count, *statistics = row
        cells.append(
            f"  [{escape(measure)}], [{escape(per)}], [{count}], "
            + ", ".join(f"[{number(value, digits)}]" for value in statistics)
            + ","
        )

    figure_blocks = [
        f'#figure(\n  image("{file}", width: 80%),\n  caption: [{escape(caption)}],\n)'
        for file, caption in (figures or {}).items()
    ]
    figure_section = (
        "= Strain maps\n\n"
        f"The figures show {escape(tint_label(options).lower())}, drawn at the "
        f"positions in the {escape(options.sheet)} sheet. White is no change. "
        "The colour scale is symmetric about zero, and its ends are set at the 98th "
        "percentile of the sizes of the values; larger values are drawn in "
        "the end colours.\n\n" + "\n\n".join(figure_blocks) + "\n\n"
        if figure_blocks
        else ""
    )
    made_with = f"TDSM {escape(version)}" if version else "TDSM"

    return f"""// Report written by {made_with}. Compile with: typst compile report.typ
#set document(title: "TDSM report: {name.replace('"', "'")}")
#set page(paper: "a4", margin: 2cm, numbering: "1")
#set text(size: 10pt)
#set heading(numbering: "1.")
#show figure: set block(above: 1.5em, below: 1.5em)

#align(center)[
  #text(18pt, weight: "bold")[Tissue deformation and strain]
  #v(-0.4em)
  #text(12pt)[{escape(name)}]
  #v(-0.4em)
  #text(9pt, fill: gray)[{made_with} · #datetime.today().display()]
]

= Data

The workbook lists {len(analysis.before)} cells, matched before and after.
Their 3D Delaunay triangulation, computed on the positions before, has
{len(mesh.tetras)} tetrahedra, {len(mesh.triangles)} triangles and
{len(mesh.edges)} edges. The same connections are applied to the positions
after.

= Summary of measures

A strain of 0.1 is a 10% increase. Normalised values are averaged over an
element and its immediate neighbours. Undefined values are left out.

#table(
  columns: {len(columns)},
  align: (left, left, right, right, right, right, right, right),
  stroke: none,
  table.hline(),
  table.header({", ".join(f"[*{c}*]" for c in columns)}),
  table.hline(stroke: 0.5pt),
{chr(10).join(cells)}
  table.hline(),
)

{figure_section}= Method and citation

Strains were calculated with {made_with}
(#link("https://github.com/gauden/tdsm")). The method is described in:

#block(inset: (left: 1em))[
  {escape(citation.PLAIN)}
  #link("https://doi.org/{DOI}")[doi:{DOI}]
]
"""
