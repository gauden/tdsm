"""Validation and alignment of the input workbook."""

import pandas as pd
import pytest

from conftest import DIM
from tdsm.data_manager import DataManager


def rewrite(path, change_after):
    sheets = pd.read_excel(path, sheet_name=None)
    sheets["After"] = change_after(sheets["After"])
    with pd.ExcelWriter(path) as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name, index=False)


def test_sheets_with_different_ids_are_rejected(workbook):
    path = workbook("random")
    rewrite(path, lambda after: after.assign(id=after.id.replace({40: 99})))

    with pytest.raises(KeyError, match="differ from other frames"):
        DataManager(str(path), dim=DIM)


def test_rows_are_matched_by_id_not_position(workbook, analyse):
    reference = analyse("random").edges_df

    path = workbook("random")
    rewrite(path, lambda after: after.iloc[::-1])
    shuffled = DataManager(str(path), dim=DIM).edges_df

    pd.testing.assert_frame_equal(reference, shuffled)


def test_missing_dim_exits(workbook):
    with pytest.raises(SystemExit):
        DataManager(str(workbook("random")), dim="")
