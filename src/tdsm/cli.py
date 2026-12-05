"""The `tdsm` command."""

from pathlib import Path

import click
import matplotlib.pyplot as plt

from tdsm import plotting
from tdsm.analysis import analyse_workbook
from tdsm.workbook import WorkbookError, image_path, results_path, write_results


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


@click.command()
@click.argument("source", type=click.Path(exists=True, dir_okay=False, path_type=Path))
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
    type=click.Choice(plotting.ARROW_DATA),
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
    "--anim",
    metavar="NAME",
    help="Also save the plot as a rotating animated GIF with this name.",
)
def main(
    source: Path,
    dim: tuple[float, float, float] | None,
    plot: str,
    quiver: bool,
    quiver_data: str,
    masking: int | None,
    scale: float,
    seed: int,
    wireframe: bool,
    anim: str | None,
) -> None:
    """Measure tissue deformation from the workbook at SOURCE.

    SOURCE is an Excel workbook with sheets named Before and After, each
    listing a cell id and its x, y and z position. The results are written to
    a workbook in a folder beside it. With --quiver or --wireframe, a plot is
    shown as well.
    """
    if quiver and quiver_data == "strains" and dim is None:
        raise click.UsageError("--quiver_data=strains needs --dim.")

    try:
        analysis = analyse_workbook(source)
    except (WorkbookError, ValueError) as error:
        raise click.ClickException(str(error)) from error

    target = write_results(analysis, results_path(source))
    click.echo(f"Results written to {target}")

    if not (quiver or wireframe):
        return
    figure = plotting.draw(
        analysis,
        sheet=plot,
        quiver=quiver,
        quiver_data=quiver_data,
        masking=masking,
        scale=scale,
        seed=seed,
        wireframe=wireframe,
        field=dim,
    )
    if anim:
        gif = plotting.save_spin(figure, image_path(source, anim))
        click.echo(f"Animation written to {gif}")
    click.echo("Showing the plot. Close its window to finish.")
    plt.show()
