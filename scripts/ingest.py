"""
Load the Online Retail II workbook into raw.online_retail_data.

Every sheet is loaded as text (ELT) plus load metadata. The table is replaced in
one transaction, so a failed load leaves the previous data in place.
"""

import argparse
import io
import logging
import os
from pathlib import Path

import pandas as pd
import psycopg2
from dotenv import load_dotenv

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "online_retail_II.xlsx"

# Mapping: xlsx column name → target DB column name
COLUMN_MAP = {
    "Invoice": "invoice_no",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "unit_price",
    "Customer ID": "customer_id",
    "Country": "country",
}
LOAD_COLUMNS = [*COLUMN_MAP.values(), "_source_sheet"]

# ALTER covers tables created before the metadata columns existed. The table is
# never dropped because dbt views depend on it.
DDL = """
    CREATE SCHEMA IF NOT EXISTS raw;
    CREATE TABLE IF NOT EXISTS raw.online_retail_data (
        invoice_no   VARCHAR(50),
        stock_code   VARCHAR(50),
        description  TEXT,
        quantity     VARCHAR(50),
        invoice_date VARCHAR(50),
        unit_price   VARCHAR(50),
        customer_id  VARCHAR(50),
        country      VARCHAR(100)
    );
    ALTER TABLE raw.online_retail_data
        ADD COLUMN IF NOT EXISTS _source_sheet TEXT,
        ADD COLUMN IF NOT EXISTS _loaded_at TIMESTAMPTZ DEFAULT now();
"""

log = logging.getLogger("ingest")


def load_sheets(path: Path) -> pd.DataFrame:
    """Read every sheet as text and stack them, using the DB column names."""
    frames = []
    for sheet, df in pd.read_excel(path, sheet_name=None, dtype=str, engine="openpyxl").items():
        missing = set(COLUMN_MAP) - set(df.columns)
        if missing:
            raise ValueError(f"Sheet '{sheet}' is missing columns: {sorted(missing)}")
        df = df.rename(columns=COLUMN_MAP)
        df["_source_sheet"] = sheet
        frames.append(df[LOAD_COLUMNS])
        log.info("Read %s rows from sheet '%s'", f"{len(df):,}", sheet)

    rows = pd.concat(frames, ignore_index=True)
    if rows.empty:
        raise ValueError(f"No rows found in {path}")
    return rows


def replace_table(conn, rows: pd.DataFrame) -> None:
    """Replace the raw table contents, or change nothing if any step fails."""
    buffer = io.StringIO()
    rows.to_csv(buffer, index=False, header=False)
    buffer.seek(0)

    with conn, conn.cursor() as cur:
        cur.execute(DDL)
        cur.execute("TRUNCATE raw.online_retail_data;")
        cur.copy_expert(
            f"COPY raw.online_retail_data ({', '.join(LOAD_COLUMNS)}) FROM STDIN WITH CSV",
            buffer,
        )
        if cur.rowcount != len(rows):
            raise RuntimeError(f"Loaded {cur.rowcount} rows, expected {len(rows)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path, default=DEFAULT_PATH, help="workbook to load")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_dotenv()

    rows = load_sheets(args.path)
    conn = psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    try:
        replace_table(conn, rows)
    finally:
        conn.close()
    log.info("Loaded %s rows into raw.online_retail_data", f"{len(rows):,}")


if __name__ == "__main__":
    main()
