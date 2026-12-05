"""The interactive app, driven without a terminal."""

import pandas as pd
import pytest
from PIL import Image
from textual.widgets import DataTable, Input, Select, Static, Switch

from tdsm.tui import TABLES, TdsmApp


async def settle(app, pilot):
    """Wait for a load or GIF to finish. (The file list keeps a worker of its
    own running for as long as the app is open, so waiting for every worker
    would never end.)"""
    await pilot.pause()
    while ours := [w for w in app.workers if w.group in ("load", "gif")]:
        await app.workers.wait_for_complete(ours)
        await pilot.pause()


def messages(app):
    return [str(notification.message) for notification in app._notifications]


def headline(app):
    return str(app.query_one("#headline", Static).render())


async def test_opening_a_workbook_fills_every_table(workbook, analyse):
    app = TdsmApp(workbook("random"))
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)

        expected = analyse("random")
        assert "40 cells, 156 tetrahedra, 331 triangles" in headline(app)
        assert app.sub_title == "random.xlsx"
        for number, attribute in enumerate(TABLES.values()):
            table = app.query_one(f"#table-{number}", DataTable)
            assert table.row_count == len(getattr(expected, attribute)), attribute
        summary = app.query_one("#summary-table", DataTable)
        assert summary.row_count == 13

        areas = app.query_one("#table-0", DataTable)
        first = [str(cell) for cell in areas.get_row_at(0)]
        assert first[0] == "(0, 3, 9)"
        assert first[3] == f"{expected.areas.area_strain.iloc[0]:.4g}"


async def test_typing_a_path_opens_it(workbook):
    path = workbook("uniaxial")
    app = TdsmApp()
    async with app.run_test(size=(140, 50)) as pilot:
        assert "No workbook open" in headline(app)

        await pilot.press("o")
        assert isinstance(app.focused, Input)
        app.focused.value = str(path)
        await pilot.press("enter")
        await settle(app, pilot)

        assert app.source == path.resolve()
        assert app.query_one("#table-1", DataTable).row_count > 0


async def test_bad_workbook_shows_the_reason_and_clears_results(workbook):
    good, bad = workbook("random"), workbook("uniaxial")
    pd.read_excel(bad, sheet_name="Before").to_excel(
        bad, sheet_name="Before", index=False
    )
    app = TdsmApp(good)
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)
        app.load(bad)
        await settle(app, pilot)

        assert "no sheet named After" in headline(app)
        assert app.analysis is None
        assert app.query_one("#table-0", DataTable).row_count == 0

        await pilot.press("s")
        await pilot.pause()
        assert "Open a workbook first." in messages(app)


async def test_missing_file_is_reported(tmp_path):
    app = TdsmApp()
    async with app.run_test(size=(140, 50)) as pilot:
        app.load(tmp_path / "nothing.xlsx")
        await settle(app, pilot)

        assert "nothing.xlsx could not be analysed" in headline(app)


async def test_saving_the_results_workbook(workbook):
    source = workbook("random")
    app = TdsmApp(source)
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)
        await pilot.press("s")
        await pilot.pause()

    target = source.parent / "random_output" / "data" / "random_results.xlsx"
    assert len(pd.read_excel(target, sheet_name="Areas")) == 331


async def test_plot_uses_the_chosen_settings(workbook, monkeypatch):
    drawn = []
    monkeypatch.setattr(
        "tdsm.tui.plotting.draw", lambda analysis, options: drawn.append(options)
    )
    monkeypatch.setattr(TdsmApp, "show_figure", staticmethod(lambda figure: None))
    monkeypatch.setattr(
        TdsmApp, "suspend", lambda self: __import__("contextlib").nullcontext()
    )

    app = TdsmApp(workbook("uniaxial"))
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)
        app.query_one("#arrows", Select).value = "means"
        app.query_one("#sheet", Select).value = "After"
        app.query_one("#masking", Input).value = "12"
        app.query_one("#scale", Input).value = "2.5"
        app.action_show_plot()
        await pilot.pause()

    (options,) = drawn
    assert (options.quiver, options.quiver_data, options.sheet) == (
        True,
        "means",
        "After",
    )
    assert (options.masking, options.scale, options.wireframe) == (12, 2.5, True)


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"#masking": "lots"}, "whole number above 0"),
        ({"#scale": "big"}, "multiplier must be a number"),
        ({"#field": "512, 1024"}, "three numbers"),
        ({"arrows": "strains"}, "Enter the field size"),
        ({"arrows": "none", "wireframe": False}, "Choose arrows, the mesh or a"),
    ],
)
async def test_invalid_plot_settings_are_explained(workbook, settings, message):
    app = TdsmApp(workbook("uniaxial"))
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)
        for target, value in settings.items():
            if target == "arrows":
                app.query_one("#arrows", Select).value = value
            elif target == "wireframe":
                app.query_one("#wireframe", Switch).value = value
            else:
                app.query_one(target, Input).value = value

        assert app.plot_options() is None
        await pilot.pause()
        assert any(message in text for text in messages(app))


async def test_saving_a_gif(workbook):
    source = workbook("uniaxial")
    app = TdsmApp(source)
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)
        app.query_one("#arrows", Select).value = "strains"
        app.query_one("#field", Input).value = "512, 1024, 20"
        app.action_save_gif()
        await settle(app, pilot)

    gif = source.parent / "uniaxial_output" / "img" / "strains_mesh_Before.gif"
    with Image.open(gif) as img:
        assert img.n_frames == 36


async def test_colour_settings_reach_the_plot_and_the_heat_map(workbook):
    source = workbook("random")
    app = TdsmApp(source)
    async with app.run_test(size=(140, 50)) as pilot:
        await settle(app, pilot)
        assert app.plot_options().tint is False

        app.query_one("#tint", Select).value = "volume"
        app.query_one("#tint_normalised", Switch).value = False
        assert app.plot_options().palette == "magenta-green"  # the default
        app.query_one("#palette", Select).value = "red-green"
        app.query_one("#sheet", Select).value = "After"
        options = app.plot_options()
        assert (options.tint, options.tint_data) == (True, "volume")
        assert (options.tint_normalised, options.palette) == (False, "red-green")

        # a triangle colour alone is something to draw
        app.query_one("#arrows", Select).value = "none"
        app.query_one("#wireframe", Switch).value = False
        assert app.plot_options() is not None

        await pilot.press("h")
        await pilot.pause()

    image = source.parent / "random_output" / "img" / "volume_heat_map_After.png"
    with Image.open(image) as img:
        assert img.format == "PNG"
