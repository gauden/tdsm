"""Reading the input workbook and writing the results workbook."""

import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO

import pandas as pd

from tdsm.measures import SHEETS

if TYPE_CHECKING:
    from tdsm.analysis import Analysis

COLUMNS = ["x", "y", "z"]


class WorkbookError(ValueError):
    """The input workbook does not have the expected layout."""


def read_workbook(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read cell positions from the `Before` and `After` sheets.

    Each sheet has a header row and four columns: a cell id, then x, y and z.
    Both sheets must list the same ids. The rows of `After` are returned in
    the order of `Before`, so that row i is the same cell in both.
    """
    path = Path(path)
    try:
        book = pd.ExcelFile(path, engine="openpyxl")
    except (zipfile.BadZipFile, KeyError, ValueError) as error:
        raise WorkbookError(f"{path.name} is not an Excel workbook (.xlsx).") from error
    with book:
        missing = [sheet for sheet in SHEETS if sheet not in book.sheet_names]
        if missing:
            raise WorkbookError(
                f"{path.name} has no sheet named {' or '.join(missing)}. "
                "Two sheets are needed, named Before and After."
            )
        frames = pd.read_excel(
            book, sheet_name=list(SHEETS), usecols="A:D", index_col=0
        )

    for sheet, frame in frames.items():
        frame.index.name = "centroid"
        if sorted(frame.columns) != COLUMNS:
            raise WorkbookError(
                f'Sheet "{sheet}": columns B to D must be headed x, y and z.'
            )
        if frame.isna().any(axis=None) or frame.index.isna().any():
            raise WorkbookError(f'Sheet "{sheet}" has empty cells.')
        if frame.index.has_duplicates:
            raise WorkbookError(f'Sheet "{sheet}" lists a cell id more than once.')
        try:
            frames[sheet] = frame[COLUMNS].astype(float)
        except (TypeError, ValueError) as error:
            raise WorkbookError(
                f'Sheet "{sheet}" has coordinates that are not numbers.'
            ) from error

    before, after = frames["Before"], frames["After"]
    if sorted(before.index) != sorted(after.index):
        raise WorkbookError("Sheets Before and After list different cell ids.")
    return before, after.reindex(before.index)


def results_path(source: str | Path) -> Path:
    """Where the results for an input workbook are written:
    `<name>_output/data/<name>_results.xlsx`, beside the input."""
    source = Path(source)
    return (
        source.parent / f"{source.stem}_output" / "data" / f"{source.stem}_results.xlsx"
    )


def image_path(source: str | Path, name: str) -> Path:
    """Where an animation for an input workbook is written:
    `<name>_output/img/<animation name>.gif`, beside the input."""
    source = Path(source)
    return (source.parent / f"{source.stem}_output" / "img" / name).with_suffix(".gif")


def write_results(analysis: Analysis, target: str | Path | BinaryIO) -> Path | None:
    """Write every table to one workbook, a sheet each.

    `target` is a path, whose folder is made if need be, or an open binary
    file. Returns the path, or None for an open file.
    """
    path = None
    if isinstance(target, (str, Path)):
        path = target = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(target, engine="openpyxl") as writer:
        for sheet, table in analysis.tables().items():
            # Excel cannot hold tuples; write "(0, 10, 13)" as text
            labels = table.select_dtypes(object).columns
            table.assign(**{c: table[c].map(str) for c in labels}).to_excel(
                writer, sheet_name=sheet
            )
    return path
