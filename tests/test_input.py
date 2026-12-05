"""Validation and alignment of the input workbook."""

import pandas as pd
import pytest

from tdsm import WorkbookError, analyse, analyse_workbook, read_workbook


def rewrite(path, change, sheet="After"):
    sheets = pd.read_excel(path, sheet_name=None)
    sheets[sheet] = change(sheets[sheet])
    with pd.ExcelWriter(path) as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name, index=False)


def test_sheets_with_different_ids_are_rejected(workbook):
    path = workbook("random")
    rewrite(path, lambda after: after.assign(id=after.id.replace({40: 99})))

    with pytest.raises(WorkbookError, match="different cell ids"):
        read_workbook(path)


def test_rows_are_matched_by_id_not_position(workbook):
    path = workbook("random")
    reference = analyse_workbook(path).edges

    rewrite(path, lambda after: after.iloc[::-1])
    shuffled = analyse_workbook(path).edges

    pd.testing.assert_frame_equal(reference, shuffled)


def test_missing_sheet_is_rejected(workbook):
    path = workbook("random")
    before = pd.read_excel(path, sheet_name="Before")
    before.to_excel(path, sheet_name="Before", index=False)

    with pytest.raises(WorkbookError, match="no sheet named After"):
        read_workbook(path)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda df: df.rename(columns={"z": "depth"}), "headed x, y and z"),
        (lambda df: df.assign(y=df.y.where(df.id != 3)), "empty cells"),
        (lambda df: df.assign(id=df.id.replace({40: 39})), "more than once"),
        (
            lambda df: df.assign(x=df.x.astype(object).where(df.id != 3, "twelve")),
            "not numbers",
        ),
    ],
)
def test_malformed_sheet_is_rejected(workbook, change, message):
    path = workbook("random")
    rewrite(path, change)

    with pytest.raises(WorkbookError, match=message):
        read_workbook(path)


def test_points_in_one_plane_cannot_be_analysed(workbook):
    before, after = read_workbook(workbook("random"))

    with pytest.raises(ValueError, match="could not be triangulated"):
        analyse(before.assign(z=0.0), after)


def test_file_that_is_not_a_workbook_is_rejected(tmp_path):
    path = tmp_path / "notes.xlsx"
    path.write_text("not a spreadsheet")

    with pytest.raises(WorkbookError, match="is not an Excel workbook"):
        read_workbook(path)
