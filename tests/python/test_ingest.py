from pathlib import Path

import pandas as pd
import pytest

from scripts.ingest import COLUMN_MAP, LOAD_COLUMNS, load_sheets

SAMPLE = Path(__file__).parent.parent / "fixtures" / "online_retail_sample.xlsx"


def write_workbook(path, **sheets):
    with pd.ExcelWriter(path) as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name, index=False)
    return path


def test_loads_every_sheet_with_its_name():
    rows = load_sheets(SAMPLE)
    assert list(rows.columns) == LOAD_COLUMNS
    assert set(rows["_source_sheet"]) == {"Year 2009-2010", "Year 2010-2011"}


def test_customer_id_has_no_decimal_suffix():
    assert not load_sheets(SAMPLE)["customer_id"].dropna().str.contains(".", regex=False).any()


def test_missing_column_names_the_sheet_and_column(tmp_path):
    good = pd.DataFrame([["1"] * 8], columns=list(COLUMN_MAP))
    path = write_workbook(tmp_path / "x.xlsx", good=good, bad=good.drop(columns="Price"))
    with pytest.raises(ValueError, match=r"'bad' is missing columns: \['Price'\]"):
        load_sheets(path)


def test_empty_workbook_is_rejected(tmp_path):
    path = write_workbook(tmp_path / "x.xlsx", empty=pd.DataFrame(columns=list(COLUMN_MAP)))
    with pytest.raises(ValueError, match="No rows found"):
        load_sheets(path)
