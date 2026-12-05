"""The interactive terminal app: `tdsm` or `tdsm tui`."""

import zipfile
from collections.abc import Iterable
from pathlib import Path
from typing import ClassVar

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult, SuspendNotSupported
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import (
    Button,
    DataTable,
    DirectoryTree,
    Footer,
    Header,
    Input,
    Label,
    Select,
    Static,
    Switch,
    TabbedContent,
    TabPane,
)

from tdsm import plotting
from tdsm.analysis import Analysis, analyse_workbook
from tdsm.geometry import DEFAULT_PALETTE, PALETTES, PlotOptions
from tdsm.summary import summarise
from tdsm.workbook import WorkbookError, image_path, results_path, write_results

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

TINTS = [
    ("No triangle colour", "none"),
    ("Colour by area strain", "area"),
    ("Colour by mean edge strain", "edge"),
    ("Colour by volume strain", "volume"),
]

ARROWS = [
    ("No arrows", "none"),
    ("Displacement from origin cell", "orig"),
    ("Displacement from mean position", "means"),
    ("Strain of each triangle", "strains"),
]

WELCOME = """\
[b]No workbook open.[/b]

Choose an .xlsx file in the list on the left, or type its path in the box
above the list and press Enter.

The workbook needs two sheets, named [b]Before[/b] and [b]After[/b]. Each
lists a cell id in column A and its x, y and z position in columns B to D.
"""


def _cell(value: object) -> Text | str:
    """Text for one cell of a table: numbers right-aligned to 4 figures."""
    if isinstance(value, (float, np.floating)):
        return Text("" if np.isnan(value) else f"{value:.4g}", justify="right")
    if isinstance(value, (int, np.integer)):
        return Text(str(value), justify="right")
    return str(value)


def _shown(path: Path) -> str:
    """A path as shown in the path box: relative to the working folder when
    it is inside it."""
    path = path.resolve()
    if path.is_relative_to(Path.cwd()):
        return str(path.relative_to(Path.cwd()))
    return str(path)


def fill(table: DataTable, frame: pd.DataFrame, *, index: bool = False) -> None:
    """Replace the content of `table` with `frame`."""
    if index:
        frame = frame.reset_index()
    table.clear(columns=True)
    table.add_columns(*(str(column) for column in frame.columns))
    table.add_rows(
        [_cell(value) for value in row]
        for row in frame.itertuples(index=False, name=None)
    )


class WorkbookTree(DirectoryTree):
    """A directory tree that lists only folders and Excel workbooks."""

    def filter_paths(self, paths: Iterable[Path]) -> Iterable[Path]:
        return [
            path
            for path in paths
            if not path.name.startswith((".", "~$"))
            and (path.is_dir() or path.suffix.lower() == ".xlsx")
        ]


class TdsmApp(App[None]):
    """Open a workbook, look through the results, and plot or save them."""

    TITLE = "TDSM"
    SUB_TITLE = "Tissue Deformation and Strain Measurement"

    CSS = """
    #sidebar { width: 40; border-right: solid $primary-darken-2; }
    #sidebar Label { margin: 1 1 0 1; text-style: bold; }
    #sidebar Input, #sidebar Select { margin: 1 1 0 1; }
    #tree { height: 1fr; min-height: 5; margin: 1 1 0 1; }
    #options { height: auto; max-height: 70%; }
    .switch-row { height: 1; margin: 1 1 0 1; }
    #sidebar .switch-row Switch { border: none; height: 1; padding: 0; }
    #sidebar .switch-row Label { margin: 0 0 0 1; text-style: none; }
    #buttons { height: auto; margin: 1 1; }
    #buttons Button { width: 1fr; margin: 0 0 1 0; }
    #headline { margin: 1 2; height: auto; }
    DataTable { height: 1fr; }
    """

    BINDINGS: ClassVar = [
        Binding("o", "open", "Open"),
        Binding("s", "save_results", "Save results"),
        Binding("p", "show_plot", "Plot"),
        Binding("g", "save_gif", "Save GIF"),
        Binding("h", "save_heat_map", "Heat map"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self, source: Path | None = None) -> None:
        super().__init__()
        self.source: Path | None = Path(source).resolve() if source else None
        self.analysis: Analysis | None = None

    def compose(self) -> ComposeResult:
        start = self.source.parent if self.source else Path.cwd()
        yield Header()
        with Horizontal():
            with Vertical(id="sidebar"):
                yield Label("Workbook")
                yield Input(placeholder="path/to/points.xlsx", id="path", compact=True)
                yield WorkbookTree(start, id="tree")
                with VerticalScroll(id="options"):
                    yield Label("Plot")
                    yield Select(
                        ARROWS,
                        value="orig",
                        allow_blank=False,
                        id="arrows",
                        compact=True,
                    )
                    yield Select(
                        [
                            ("Mesh at Before positions", "Before"),
                            ("Mesh at After positions", "After"),
                        ],
                        value="Before",
                        allow_blank=False,
                        id="sheet",
                        compact=True,
                    )
                    with Horizontal(classes="switch-row"):
                        yield Switch(value=True, id="wireframe")
                        yield Label("Draw the mesh")
                    yield Select(
                        TINTS, value="none", allow_blank=False, id="tint", compact=True
                    )
                    with Horizontal(classes="switch-row"):
                        yield Switch(value=True, id="tint_normalised")
                        yield Label("Colour by normalised values")
                    yield Select(
                        [(f"Colours: {name}", name) for name in PALETTES],
                        value=DEFAULT_PALETTE,
                        allow_blank=False,
                        id="palette",
                        compact=True,
                    )
                    yield Input(
                        placeholder="Arrows to draw (blank: all)",
                        id="masking",
                        compact=True,
                    )
                    yield Input(
                        placeholder="Arrow length multiplier (1)",
                        id="scale",
                        compact=True,
                    )
                    yield Input(
                        placeholder="Field x, y, z (for strain)",
                        id="field",
                        compact=True,
                    )
                    with Vertical(id="buttons"):
                        yield Button(
                            "Show plot", id="show_plot", variant="primary", compact=True
                        )
                        yield Button("Save GIF", id="save_gif", compact=True)
                        yield Button("Save heat map", id="save_heat_map", compact=True)
                        yield Button(
                            "Save results workbook", id="save_results", compact=True
                        )
            with TabbedContent(id="tabs"):
                with TabPane("Summary", id="summary"):
                    yield Static(WELCOME, id="headline")
                    yield DataTable(id="summary-table", zebra_stripes=True)
                for number, title in enumerate(TABLES):
                    with TabPane(title, id=f"tab-{number}"):
                        yield DataTable(id=f"table-{number}", zebra_stripes=True)
        yield Footer()

    def on_mount(self) -> None:
        if self.source:
            self.query_one("#path", Input).value = _shown(self.source)
            self.load(self.source)
        else:
            self.query_one("#tree").focus()

    # ----- opening a workbook

    def action_open(self) -> None:
        self.query_one("#path", Input).focus()

    @on(DirectoryTree.FileSelected, "#tree")
    def _file_chosen(self, event: DirectoryTree.FileSelected) -> None:
        self.query_one("#path", Input).value = _shown(event.path)
        self.load(event.path)

    @on(Input.Submitted, "#path")
    def _path_entered(self, event: Input.Submitted) -> None:
        if event.value.strip():
            self.load(Path(event.value.strip()).expanduser())

    @work(thread=True, exclusive=True, group="load")
    def load(self, path: Path) -> None:
        """Analyse the workbook at `path` and show the results."""
        try:
            analysis = analyse_workbook(path)
        except (WorkbookError, ValueError, OSError, zipfile.BadZipFile) as error:
            self.call_from_thread(self._show_problem, path, str(error))
        else:
            self.call_from_thread(self._show_analysis, path.resolve(), analysis)

    def _show_problem(self, path: Path, message: str) -> None:
        self.source, self.analysis = None, None
        self.sub_title = self.SUB_TITLE
        headline = f"[b red]{path.name} could not be analysed.[/b red]\n\n{message}"
        self.query_one("#headline", Static).update(headline)
        for table in self.query(DataTable):
            table.clear(columns=True)
        self.query_one("#tabs", TabbedContent).active = "summary"
        self.notify(message, title="Could not analyse", severity="error")

    def _show_analysis(self, path: Path, analysis: Analysis) -> None:
        self.source, self.analysis = path, analysis
        self.sub_title = path.name
        mesh = analysis.mesh
        self.query_one("#headline", Static).update(
            f"[b]{path.name}[/b]\n"
            f"{len(analysis.before)} cells, {len(mesh.tetras)} tetrahedra, "
            f"{len(mesh.triangles)} triangles, {len(mesh.edges)} edges"
        )
        fill(self.query_one("#summary-table", DataTable), summarise(analysis))
        if self.focused is None or isinstance(self.focused, Input):
            # leave the path box, so that the keys in the footer work
            self.query_one("#summary-table", DataTable).focus()
        for number, attribute in enumerate(TABLES.values()):
            frame = getattr(analysis, attribute)
            fill(
                self.query_one(f"#table-{number}", DataTable),
                frame,
                index=attribute.startswith("displacement"),
            )

    # ----- saving and plotting

    @on(Button.Pressed)
    def _button(self, event: Button.Pressed) -> None:
        self.run_action(event.button.id or "")

    def _has_analysis(self) -> bool:
        if self.analysis is None:
            self.notify("Open a workbook first.", severity="warning")
        return self.analysis is not None

    def action_save_results(self) -> None:
        if self._has_analysis():
            target = write_results(self.analysis, results_path(self.source))
            self.notify(str(target), title="Results workbook saved")

    def plot_options(self, *, for_heat_map: bool = False) -> PlotOptions | None:
        """Read the plot settings; None, with a message, if they are not valid.

        A heat map needs only the strain, sheet and colours, so the checks on
        the arrow settings are skipped for it.
        """

        def entered(widget_id: str) -> str:
            return self.query_one(widget_id, Input).value.strip()

        arrows = self.query_one("#arrows", Select).value
        wireframe = self.query_one("#wireframe", Switch).value
        tint = self.query_one("#tint", Select).value
        colours = {
            "tint": tint != "none",
            "tint_data": "area" if tint == "none" else tint,
            "tint_normalised": self.query_one("#tint_normalised", Switch).value,
            "palette": self.query_one("#palette", Select).value,
        }
        if for_heat_map:
            return PlotOptions(sheet=self.query_one("#sheet", Select).value, **colours)
        problem = None
        masking: int | None = None
        scale = 1.0
        field: tuple[float, ...] | None = None
        try:
            masking = int(entered("#masking")) if entered("#masking") else None
        except ValueError:
            masking = 0
        try:
            scale = float(entered("#scale")) if entered("#scale") else 1.0
        except ValueError:
            problem = "The arrow length multiplier must be a number."
        try:
            if entered("#field"):
                field = tuple(float(part) for part in entered("#field").split(","))
        except ValueError:
            field = ()

        if arrows == "none" and not wireframe and tint == "none":
            problem = "Choose arrows, the mesh or a triangle colour."
        elif masking is not None and masking < 1:
            problem = "The number of arrows to draw must be a whole number above 0."
        elif field is not None and len(field) != 3:
            problem = 'The field size must be three numbers, such as "512, 1024, 20".'
        elif arrows == "strains" and field is None:
            problem = "Enter the field size to draw strain arrows."
        if problem:
            self.notify(problem, title="Plot settings", severity="error")
            return None
        return PlotOptions(
            sheet=self.query_one("#sheet", Select).value,
            quiver=arrows != "none",
            quiver_data="orig" if arrows == "none" else arrows,
            masking=masking,
            scale=scale,
            wireframe=wireframe,
            field=field,
            **colours,
        )

    def action_save_heat_map(self) -> None:
        if self._has_analysis() and (options := self.plot_options(for_heat_map=True)):
            name = f"{options.tint_data}_heat_map_{options.sheet}"
            figure = plotting.draw_heat_map(self.analysis, options, Figure())
            target = plotting.save_image(figure, image_path(self.source, name))
            self.notify(str(target), title="Heat map saved")

    def action_show_plot(self) -> None:
        if self._has_analysis() and (options := self.plot_options()):
            try:
                with self.suspend():
                    print("Showing the plot. Close its window to return to TDSM.")
                    self.show_figure(plotting.draw(self.analysis, options))
            except SuspendNotSupported:
                self.notify(
                    "A plot window cannot be opened from this terminal. "
                    "Save a GIF instead, or use `tdsm run`.",
                    severity="error",
                )

    @staticmethod
    def show_figure(figure: Figure) -> None:
        plt.show()
        plt.close(figure)

    def action_save_gif(self) -> None:
        if self._has_analysis() and (options := self.plot_options()):
            name = options.quiver_data if options.quiver else "mesh"
            if options.wireframe and options.quiver:
                name += "_mesh"
            if options.tint:
                name += f"_{options.tint_data}"
            self.notify("Drawing 36 frames…", title="Saving GIF")
            self._save_gif(options, image_path(self.source, f"{name}_{options.sheet}"))

    @work(thread=True, exclusive=True, group="gif")
    def _save_gif(self, options: PlotOptions, target: Path) -> None:
        # a Figure made directly, not through pyplot, can be drawn off the
        # main thread
        figure = plotting.draw(self.analysis, options, Figure())
        plotting.save_spin(figure, target)
        self.call_from_thread(self.notify, str(target), title="GIF saved")
