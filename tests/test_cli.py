"""End-to-end runs of the command line, with plots drawn off-screen."""

import pandas as pd
from click.testing import CliRunner
from PIL import Image

from conftest import DIM
from tdsm.cli import analyze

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


def test_analysis_writes_results_workbook(workbook):
    source = workbook("random")

    result = CliRunner().invoke(analyze, [str(source), f"--dim={DIM}"])

    assert result.exit_code == 0, result.output
    target = source.parent / "random_output" / "data" / "random_results.xlsx"
    book = pd.read_excel(target, sheet_name=None)
    assert list(book) == EXPECTED_SHEETS
    areas = book["Areas"]
    assert len(areas) == 331
    assert areas.triangles.iloc[0].startswith("(")


def test_second_run_reuses_cache_and_gives_same_workbook(workbook):
    source = workbook("random")
    args = [str(source), f"--dim={DIM}"]
    target = source.parent / "random_output" / "data" / "random_results.xlsx"

    assert CliRunner().invoke(analyze, args).exit_code == 0
    first = pd.read_excel(target, sheet_name=None)
    second_run = CliRunner().invoke(analyze, args)
    assert second_run.exit_code == 0, second_run.output
    assert "Strain loaded" in second_run.output
    second = pd.read_excel(target, sheet_name=None)

    for sheet in EXPECTED_SHEETS:
        pd.testing.assert_frame_equal(first[sheet], second[sheet])


def test_plot_and_animation(workbook):
    source = workbook("uniaxial")

    result = CliRunner().invoke(
        analyze,
        [
            str(source),
            f"--dim={DIM}",
            "--quiver",
            "--wireframe",
            "--plot=After",
            "--masking=20",
            "--scale=2",
            "--quiver_data=means",
            "--anim=spin",
        ],
    )

    assert result.exit_code == 0, result.output
    gif = source.parent / "uniaxial_output" / "img" / "spin.gif"
    with Image.open(gif) as img:
        assert img.n_frames == 36


def test_strain_quiver(workbook):
    source = workbook("uniaxial")

    result = CliRunner().invoke(
        analyze, [str(source), f"--dim={DIM}", "--quiver", "--quiver_data=strains"]
    )

    assert result.exit_code == 0, result.output
