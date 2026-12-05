"""The Typst report and the citation formats."""

import json
import zipfile
from io import BytesIO
from pathlib import Path

import pytest
import typst
from matplotlib.figure import Figure

from tdsm import citation, plotting, web
from tdsm.geometry import PlotOptions
from tdsm.report import escape, number, typst_report

ROOT = Path(__file__).parent.parent


def png(figure) -> bytes:
    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=60)
    return buffer.getvalue()


def test_escape_and_number():
    assert escape("a_b #1 [x] $5 *bold*") == r"a\_b \#1 \[x\] \$5 \*bold\*"
    assert number(-0.25) == "−0.25"  # a true minus sign
    assert number(float("nan")) == "–"
    assert number(1234.5678, digits=6) == "1234.57"


def test_report_text(analyse):
    analysis = analyse("random")
    options = PlotOptions(tint_data="edge", sheet="After")

    text = typst_report(
        analysis,
        name="my_points #1.xlsx",
        options=options,
        figures={"heat_map.png": "A map."},
        version="9.9",
    )

    assert r"my\_points \#1.xlsx" in text
    assert "40 cells" in text and "156 tetrahedra" in text
    assert "[Volume strain], [tetrahedron], [156]" in text
    assert 'image("heat_map.png"' in text and "[A map.]" in text
    assert "mean edge strain, normalised" in text and "After sheet" in text
    assert "Galea GL, Cho Y" in text and citation.DOI in text
    assert "TDSM 9.9" in text


def test_report_without_figures_has_no_figure_section(analyse):
    text = typst_report(analyse("random"), name="points.xlsx", options=PlotOptions())

    assert "= Strain maps" not in text and "#figure" not in text


@pytest.mark.parametrize("fixture", ["random", "cube"])
def test_report_zip_compiles_to_pdf(analyse, tmp_path, fixture):
    """The report must be valid Typst, including for awkward names and for
    the cube, where some measures have no defined values."""
    analysis = analyse(fixture)
    options = PlotOptions(tint=True, wireframe=True)
    images = {
        "heat_map.png": (
            "Strain over the x-y plane.",
            png(plotting.draw_heat_map(analysis, options, Figure())),
        ),
        "mesh.png": ("The mesh.", png(plotting.draw(analysis, options, Figure()))),
    }

    data = web.report_zip(
        analysis, name='odd "name" [1] #2 @x <y>.xlsx', options=options, images=images
    )

    with zipfile.ZipFile(BytesIO(data)) as archive:
        assert sorted(archive.namelist()) == [
            "README.txt",
            "heat_map.png",
            "mesh.png",
            "report.typ",
        ]
        assert "typst compile report.typ" in archive.read("README.txt").decode()
        archive.extractall(tmp_path)
    pdf = typst.compile(tmp_path / "report.typ")
    assert pdf[:5] == b"%PDF-"


def test_citation_formats():
    bib, ris, enw = citation.bibtex(), citation.ris(), citation.endnote()

    assert bib.startswith("@article{galeaBiomechanicalCouplingFacilitates2017,")
    assert "Galea, Gabriel L. and Cho, Young-June and Galea, Gauden and Molè" in bib
    assert "pages   = {E5177--E5186}" in bib
    assert "doi     = {10.1073/pnas.1700934114}" in bib

    lines = ris.split("\r\n")
    assert lines[0] == "TY  - JOUR" and lines[-2] == "ER  - "
    assert lines.count("AU  - Galea, Gauden") == 1
    assert sum(line.startswith("AU  - ") for line in lines) == 11
    assert {"PY  - 2017", "VL  - 114", "IS  - 26", "SP  - E5177"} <= set(lines)
    assert all(line[2:6] == "  - " for line in lines[:-1])

    assert enw.startswith("%0 Journal Article\n%A Galea, Gabriel L.\n")
    assert enw.count("%A ") == 11 and "%P E5177-E5186" in enw

    (item,) = json.loads(citation.csl_json())
    assert item["type"] == "article-journal" and item["DOI"] == citation.DOI
    assert item["author"][3] == {"family": "Molè", "given": "Matteo A."}
    assert item["issued"] == {"date-parts": [[2017, 6]]}

    assert citation.plain().startswith("Galea GL, Cho Y-J, Galea G, et al. Biomech")
    assert "2017; 114: E5177–86. doi:10.1073/pnas.1700934114" in citation.plain()


def test_citation_export_names_each_file():
    names = {citation.export(name)[0] for name in citation.FORMATS}

    assert names == {
        "tdsm_citation.bib",
        "tdsm_citation.ris",
        "tdsm_citation.enw",
        "tdsm_citation.json",
        "tdsm_citation.txt",
    }
    assert citation.export("ris")[2].decode("utf-8") == citation.ris()


def test_documents_give_the_same_reference():
    """The README and CITATION.cff must agree with the package."""
    readme = (ROOT / "README.md").read_text()
    cff = (ROOT / "CITATION.cff").read_text()

    assert citation.bibtex().strip() in readme
    styled = citation.PLAIN.replace(
        citation.JOURNAL_SHORT, f"*{citation.JOURNAL_SHORT}*"
    )
    assert styled in readme
    for family, given in citation.AUTHORS:
        assert f'family-names: "{family}"' in cff
        assert f'given-names: "{given}"' in cff
    assert citation.DOI in cff
