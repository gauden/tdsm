"""End-to-end runs of the command line, with plots drawn off-screen."""

import pandas as pd
import pytest
from click.testing import CliRunner
from PIL import Image

from tdsm.cli import main

EXPECTED_SHEETS = [
    "Before",
    "After",
    "Strain",
    "Shear",
    "Lengths",
    "Edges",
    "Areas",
    "Volumes",
    "Displacement_Origin",
    "Displacement_Mean",
    "Mapping",
]


def run(*args):
    return CliRunner().invoke(main, ["run", *(str(arg) for arg in args)])


def test_analysis_writes_results_workbook(workbook, analyse):
    source = workbook("random")

    result = run(source)

    assert result.exit_code == 0, result.output
    target = source.parent / "random_output" / "data" / "random_results.xlsx"
    assert str(target) in result.output.replace("\n", "")
    book = pd.read_excel(target, sheet_name=None)
    assert list(book) == EXPECTED_SHEETS
    areas = book["Areas"]
    assert len(areas) == 331
    assert areas.triangles.iloc[0] == "(0, 3, 9)"
    # 4 triangles x 3 edges x 2 vertices for each tetrahedron
    assert len(book["Mapping"]) == 24 * len(book["Volumes"])
    assert list(book["Mapping"].iloc[1])[1:] == [
        "(0, 3, 9, 14)",
        "(0, 3, 9)",
        "(0, 3)",
        "(3,)",
    ]
    # the workbook holds what the analysis computed
    pd.testing.assert_series_equal(
        areas.area_strain,
        analyse("random").areas.area_strain,
        check_names=False,
        check_index=False,
    )


def test_nothing_else_is_written(workbook, tmp_path):
    source = workbook("random")

    assert run(source).exit_code == 0

    written = sorted(
        p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file()
    )
    assert [str(p) for p in written] == [
        "data/random.xlsx",
        "data/random_output/data/random_results.xlsx",
    ]


def test_plot_and_animation(workbook):
    source = workbook("uniaxial")

    result = run(
        source,
        "--quiver",
        "--wireframe",
        "--plot=After",
        "--masking=20",
        "--scale=2",
        "--quiver_data=means",
        "--anim=spin",
    )

    assert result.exit_code == 0, result.output
    gif = source.parent / "uniaxial_output" / "img" / "spin.gif"
    with Image.open(gif) as img:
        assert img.n_frames == 36


@pytest.mark.parametrize("sheet", ["Before", "After"])
def test_wireframe_alone(workbook, sheet):
    result = run(workbook("uniaxial"), "--wireframe", f"--plot={sheet}")

    assert result.exit_code == 0, result.output


def test_strain_quiver(workbook):
    result = run(
        workbook("uniaxial"), "--dim=512, 1024, 20", "--quiver", "--quiver_data=strains"
    )

    assert result.exit_code == 0, result.output


def test_strain_quiver_needs_field_size(workbook):
    result = run(workbook("uniaxial"), "--quiver", "--quiver_data=strains")

    assert result.exit_code == 2
    assert "needs --dim" in result.output


def test_bad_field_size_is_reported(workbook):
    result = run(workbook("uniaxial"), "--dim=512 by 1024")

    assert result.exit_code == 2
    assert "not three comma-separated numbers" in result.output


def test_bad_workbook_is_reported_without_traceback(workbook):
    source = workbook("random")
    pd.read_excel(source, sheet_name="Before").to_excel(
        source, sheet_name="Before", index=False
    )

    result = run(source)

    assert result.exit_code == 1
    assert "no sheet named After" in result.output


def test_command_without_run_is_read_as_run(workbook):
    """The form of the command before version 2.2."""
    source = workbook("random")

    result = CliRunner().invoke(main, [str(source), "--wireframe", "--no-show"])

    assert result.exit_code == 0, result.output
    assert (source.parent / "random_output" / "data" / "random_results.xlsx").exists()


def test_no_show_draws_without_opening_a_window(workbook, monkeypatch):
    opened = []
    monkeypatch.setattr("tdsm.cli.plt.show", lambda: opened.append(True))
    source = workbook("uniaxial")

    assert run(source, "--wireframe", "--anim=mesh", "--no-show").exit_code == 0
    assert not opened
    assert (source.parent / "uniaxial_output" / "img" / "mesh.gif").exists()

    assert run(source, "--wireframe").exit_code == 0
    assert opened


def test_bare_command_opens_the_app(monkeypatch):
    started = []
    monkeypatch.setattr("tdsm.tui.TdsmApp.run", lambda self: started.append(self))

    assert CliRunner().invoke(main, []).exit_code == 0
    assert len(started) == 1 and started[0].source is None


def test_tinted_plot_and_heat_map(workbook):
    source = workbook("random")

    result = run(
        source,
        "--tint",
        "--tint_data=edge",
        "--tint_values=raw",
        "--palette=red-green",
        "--wireframe",
        "--anim=tinted",
        "--heatmap=edge_map",
        "--no-show",
    )

    assert result.exit_code == 0, result.output
    images = source.parent / "random_output" / "img"
    with Image.open(images / "tinted.gif") as img:
        assert img.n_frames == 36
    with Image.open(images / "edge_map.png") as img:
        assert img.format == "PNG"


def test_heat_map_alone_needs_no_other_plot(workbook, monkeypatch):
    opened = []
    monkeypatch.setattr("tdsm.cli.plt.show", lambda: opened.append(True))
    source = workbook("uniaxial")

    result = run(source, "--heatmap=area")

    assert result.exit_code == 0, result.output
    assert (source.parent / "uniaxial_output" / "img" / "area.png").exists()
    assert opened  # the map is shown unless --no-show is given
