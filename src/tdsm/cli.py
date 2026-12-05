"""The `tdsm` command."""

from pathlib import Path

import click
import matplotlib.pyplot as plt

from tdsm import plotting
from tdsm.analysis import analyse_workbook
from tdsm.geometry import (
    ARROW_DATA,
    DEFAULT_PALETTE,
    PALETTES,
    TINT_DATA,
    PlotOptions,
)
from tdsm.workbook import WorkbookError, image_path, results_path, write_results

SOURCE = click.Path(exists=True, dir_okay=False, path_type=Path)


def _parse_field(
    ctx: click.Context, param: click.Parameter, value: str | None
) -> tuple[float, float, float] | None:
    if not value:
        return None
    try:
        x, y, z = (float(part) for part in value.split(","))
    except ValueError:
        raise click.BadParameter(
            f'"{value}" is not three comma-separated numbers such as "512, 1024, 20".'
        ) from None
    return x, y, z


class _Group(click.Group):
    """`tdsm points.xlsx ...` is read as `tdsm run points.xlsx ...`, the form
    of the command before version 2.2."""

    def parse_args(self, ctx: click.Context, args: list[str]) -> list[str]:
        if args and args[0] not in self.commands and not args[0].startswith("-"):
            args = ["run", *args]
        return super().parse_args(ctx, args)


@click.group(cls=_Group, invoke_without_command=True)
@click.version_option(package_name="tdsm")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Measure tissue deformation from matched 3D cell positions.

    Without a command, the interactive app is opened.
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(tui)


@main.command()
@click.argument("source", type=SOURCE, required=False)
def tui(source: Path | None) -> None:
    """Open the interactive app, on the workbook at SOURCE if one is given."""
    from tdsm.tui import TdsmApp

    TdsmApp(source).run()


@main.command()
@click.argument("source", type=SOURCE)
@click.option(
    "--dim",
    callback=_parse_field,
    help="The x, y and z lengths of the microscope field, as a comma-separated "
    'list such as "512, 1024, 20". Only needed with --quiver_data=strains, '
    "where it sets the length of the arrows.",
)
@click.option(
    "--plot",
    type=click.Choice(["Before", "After"]),
    default="Before",
    show_default=True,
    help="The worksheet whose positions the wireframe is drawn at.",
)
@click.option("--quiver", is_flag=True, help="Draw arrows.")
@click.option(
    "--quiver_data",
    type=click.Choice(ARROW_DATA),
    default="orig",
    show_default=True,
    help='What the arrows show. "orig": displacement of each cell relative to '
    'the cell nearest the origin. "means": displacement relative to the mean '
    'position. "strains": normalised strain of each triangle.',
)
@click.option(
    "--masking",
    type=click.IntRange(min=1),
    help="Draw only this many arrows, chosen at random.",
)
@click.option(
    "--scale",
    default=1.0,
    show_default=True,
    help="Multiply the length of the arrows by this number.",
)
@click.option(
    "--seed",
    default=1234,
    show_default=True,
    help="Seed for the random choice of arrows made by --masking.",
)
@click.option("--wireframe", is_flag=True, help="Draw the edges of the mesh.")
@click.option(
    "--tint",
    is_flag=True,
    help="Fill each triangle with a colour for its strain: expansion in one "
    "colour, compression in the other.",
)
@click.option(
    "--tint_data",
    type=click.Choice(list(TINT_DATA)),
    default="area",
    show_default=True,
    help='The strain shown by --tint and --heatmap. "area": change in triangle '
    'area. "edge": mean strain of the triangle\'s edges, the measure mapped in '
    'the paper. "volume": volume strain of the tetrahedra the triangle belongs to.',
)
@click.option(
    "--tint_values",
    type=click.Choice(["normalised", "raw"]),
    default="normalised",
    show_default=True,
    help="Whether colours show the neighbour-averaged values or the raw ones.",
)
@click.option(
    "--palette",
    type=click.Choice(list(PALETTES)),
    default=DEFAULT_PALETTE,
    show_default=True,
    help="Colours for expansion and compression. magenta-green can be read "
    "with red-green colour blindness; red-green is the pairing in the paper.",
)
@click.option(
    "--heatmap",
    metavar="NAME",
    help="Save a flat heat map of the strain over the x-y plane as a PNG image "
    "with this name.",
)
@click.option(
    "--anim",
    metavar="NAME",
    help="Save the plot as a rotating animated GIF with this name.",
)
@click.option(
    "--show/--no-show",
    default=True,
    show_default=True,
    help="Open the plot in a window. Use --no-show in scripts.",
)
def run(
    source: Path,
    dim: tuple[float, float, float] | None,
    plot: str,
    quiver: bool,
    quiver_data: str,
    masking: int | None,
    scale: float,
    seed: int,
    wireframe: bool,
    tint: bool,
    tint_data: str,
    tint_values: str,
    palette: str,
    heatmap: str | None,
    anim: str | None,
    show: bool,
) -> None:
    """Analyse the workbook at SOURCE and write the results workbook.

    SOURCE is an Excel workbook with sheets named Before and After, each
    listing a cell id and its x, y and z position. The results are written to
    a workbook in a folder beside it. With --quiver, --wireframe or --tint, a
    3D plot is drawn as well; --heatmap saves a flat map of strain.
    """
    try:
        options = PlotOptions(
            sheet=plot,
            quiver=quiver,
            quiver_data=quiver_data,
            masking=masking,
            scale=scale,
            seed=seed,
            wireframe=wireframe,
            field=dim,
            tint=tint,
            tint_data=tint_data,
            tint_normalised=tint_values == "normalised",
            palette=palette,
        )
    except ValueError:
        raise click.UsageError("--quiver_data=strains needs --dim.") from None

    try:
        analysis = analyse_workbook(source)
    except (WorkbookError, ValueError) as error:
        raise click.ClickException(str(error)) from error

    target = write_results(analysis, results_path(source))
    click.echo(f"Results written to {target}")

    if heatmap:
        flat = plotting.draw_heat_map(analysis, options)
        image = plotting.save_image(flat, image_path(source, heatmap))
        click.echo(f"Heat map written to {image}")
    drawing = quiver or wireframe or tint
    if drawing:
        figure = plotting.draw(analysis, options)
        if anim:
            gif = plotting.save_spin(figure, image_path(source, anim))
            click.echo(f"Animation written to {gif}")
    if show and (drawing or heatmap):
        click.echo("Showing the plot. Close its window to finish.")
        plt.show()
