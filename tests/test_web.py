"""The data behind the browser app, and the assembly of the static site.

The page itself (web/main.py) only runs in a browser and is not tested here.
"""

import importlib.util
import json
import subprocess
import sys
import tomllib
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tdsm import citation, web
from tdsm.geometry import PALETTES, PlotOptions

ROOT = Path(__file__).parent.parent


def load_build():
    spec = importlib.util.spec_from_file_location("build", ROOT / "web" / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_figure_has_mesh_and_arrows(analyse):
    analysis = analyse("uniaxial")
    options = PlotOptions(quiver=True, quiver_data="means", wireframe=True, scale=2.0)

    figure = web.plotly_figure(analysis, options)
    mesh, arrows, tips = figure["data"]

    # two ends and a gap for each edge
    assert len(mesh["x"]) == 3 * len(analysis.mesh.edges)
    assert mesh["x"][2::3] == [None] * len(analysis.mesh.edges)
    assert len(tips["x"]) == len(analysis.before)

    # each arrow runs from its tail to the cell's position after
    after = analysis.positions("After")
    moved = analysis.displacement_mean[[f"{a}_displacement" for a in "xyz"]].to_numpy()
    np.testing.assert_allclose(arrows["x"][1::3], after[:, 0])
    np.testing.assert_allclose(arrows["x"][0::3], after[:, 0] - 2.0 * moved[:, 0])
    assert tips["y"] == after[:, 1].tolist()


def test_figure_is_valid_json_without_undefined_arrows(analyse):
    cube = analyse("cube")  # some triangles have no defined strain
    options = PlotOptions(quiver=True, quiver_data="strains", field=(1.0, 1.0, 1.0))

    figure = web.plotly_figure(cube, options)

    text = json.dumps(figure, allow_nan=False)  # raises if NaN is left in
    assert json.loads(text)["data"][0]["name"] == "Arrows"
    assert len(figure["data"][1]["x"]) < len(cube.strain)


def test_mesh_only_and_masking(analyse):
    analysis = analyse("random")

    (mesh,) = web.plotly_figure(analysis, PlotOptions(wireframe=True))["data"]
    assert mesh["name"] == "Mesh"

    masked = web.plotly_figure(analysis, PlotOptions(quiver=True, masking=7))
    assert [len(trace["x"]) for trace in masked["data"]] == [21, 7]


def test_table_html(analyse):
    areas = analyse("random").areas

    text = web.table_html(areas)

    assert text.count("<tr>") == len(areas) + 1
    assert "<th>area_strain</th>" in text
    assert "<td>(0, 3, 9)</td>" in text
    assert f'<td class="num">{areas.area_strain.iloc[0]:.4g}</td>' in text
    assert "note" not in text


def test_table_html_limits_rows_and_escapes():
    frame = pd.DataFrame({"a<b": ["x&y", "z", "w"], "n": [1.5, np.nan, 3.0]})

    text = web.table_html(frame, limit=2)

    assert "<th>a&lt;b</th>" in text and "<td>x&amp;y</td>" in text
    assert '<td class="num"></td>' in text  # an undefined value is left blank
    assert text.count("<tr>") == 3
    assert "Showing the first 2 of 3 rows" in text


def test_table_html_can_show_the_index(analyse):
    text = web.table_html(analyse("random").displacement_mean, index=True)

    assert "<th>centroid</th>" in text


def test_results_bytes_is_the_results_workbook(analyse):
    analysis = analyse("random")

    book = pd.read_excel(BytesIO(web.results_bytes(analysis)), sheet_name=None)

    assert list(book) == list(analysis.tables())
    np.testing.assert_allclose(book["Areas"].area_strain, analysis.areas.area_strain)


def test_headline(analyse):
    assert web.headline(analyse("random")) == (
        "40 cells, 156 tetrahedra, 331 triangles, 214 edges"
    )


def test_version_matches_the_package():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]

    assert project["version"] == web.VERSION


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    return load_build().build(tmp_path_factory.mktemp("site") / "out")


def test_site_has_every_file_the_page_asks_for(site):
    config = tomllib.loads((site / "pyscript.toml").read_text())
    sources = [s for s in config["files"] if not s.startswith("{")]

    assert sources, "no files listed"
    for source in sources:
        assert (site / source).is_file(), source
    for name in ["index.html", "style.css", "menu.js", "main.py", "example.xlsx"]:
        assert (site / name).exists(), name
    page = (site / "index.html").read_text()
    assert 'src="main.py"' in page and 'config="pyscript.toml"' in page
    assert 'href="icon.svg"' in page and 'src="icon.svg"' in page
    assert (site / "icon.svg").exists() and 'src="menu.js"' in page
    assert (site / ".nojekyll").exists()


def test_site_package_runs_with_only_the_browser_packages(site):
    """The copied modules must work without the packages that are not loaded
    in the browser (Matplotlib, Click, Textual, Pillow)."""
    script = """
import sys
for name in ("matplotlib", "click", "textual", "PIL", "rich"):
    sys.modules[name] = None  # importing any of these now fails
sys.path.insert(0, sys.argv[1])
import tdsm
from tdsm import web
from tdsm.geometry import PlotOptions
from tdsm.summary import summarise
assert tdsm.__file__.startswith(sys.argv[1]), tdsm.__file__
analysis = tdsm.analyse_workbook(sys.argv[1] + "/example.xlsx")
web.plotly_figure(analysis, PlotOptions(quiver=True, wireframe=True))
web.table_html(summarise(analysis))
assert web.results_bytes(analysis)[:2] == b"PK"
print(web.headline(analysis))
"""
    done = subprocess.run(
        [sys.executable, "-I", "-c", script, str(site)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert done.returncode == 0, done.stderr
    assert done.stdout.startswith("40 cells")


def test_main_script_uses_only_names_that_exist(site):
    """A cheap check of the browser script, which cannot be run here: it must
    compile, and every tdsm.web attribute it uses must exist."""
    import ast

    source = (site / "main.py").read_text()
    tree = ast.parse(source)
    used = {
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "web"
    }

    assert used
    assert all(hasattr(web, name) for name in used), used


def test_menus_offer_every_view_setting_and_export(site):
    page = (site / "index.html").read_text()
    script = (site / "main.py").read_text()
    menu = (site / "menu.js").read_text()
    styles = (site / "style.css").read_text()

    for title in ["Summary", "Plot", "Heat map", *web.TABLES]:
        assert f'data-action="view:{title}"' in page, title
    for palette in PALETTES:
        assert f'data-action="setting:palette:{palette}"' in page
    assert 'palette: "magenta-green"' in menu  # the default
    for theme in ["auto", "light", "dark"]:
        assert f'data-action="setting:theme:{theme}"' in page
    assert '[data-theme="dark"]' in styles and "prefers-color-scheme: dark" in styles
    for name in citation.FORMATS:
        assert f'data-action="cite:{name}"' in page, name
    for action in ["xlsx", "csv", "png", "typst"]:
        assert f'data-action="export:{action}"' in page
        assert f'"export:{action}"' in script, action
    for name in ["format", "typst", "cite", "about"]:
        assert f'data-action="help:{name}"' in page
        assert f'id="dialog-{name}"' in page
    assert 'id="ouroboros"' in page and "#ffd43b" in page and "#3776ab" in page


def test_page_shows_the_same_bibtex_as_the_package(site):
    page = (site / "index.html").read_text()
    shown = page.split('<pre id="bibtex">')[1].split("</pre>")[0]

    assert shown.strip() == citation.bibtex().strip()


def test_table_csv_keeps_full_precision(analyse):
    areas = analyse("random").areas

    back = pd.read_csv(BytesIO(web.table_csv(areas)))

    assert list(back.columns) == list(areas.columns)
    assert back.triangles.iloc[0] == "(0, 3, 9)"
    np.testing.assert_allclose(back.area_strain, areas.area_strain, rtol=1e-15)

    moved = pd.read_csv(
        BytesIO(web.table_csv(analyse("random").displacement_mean, index=True))
    )
    assert moved.columns[0] == "centroid"


def test_table_html_digits(analyse):
    areas = analyse("random").areas

    text = web.table_html(areas, digits=6)

    assert f'<td class="num">{areas.area_strain.iloc[0]:.6g}</td>' in text
