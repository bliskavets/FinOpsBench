import argparse
import sqlite3

"""
This script generates a minimal SQLite database that contains the data
necessary to answer the question:
    "What is the total value of the forfeited units?"

Only the information strictly required for that computation is stored.
The main table (`unit_activity`) mirrors the excerpted disclosure table
from the scenario.  The two columns `units` and `fair_value` keep the
raw strings that appear in the report so that downstream tooling can
choose to parse them exactly as they are found in filings.

Schema
------
unit_activity
    id           INTEGER PRIMARY KEY
    row_label    TEXT    -- e.g. "granted", "forfeited", ...
    units        TEXT    -- raw string, e.g. "-3 ( 3 )" (thousands)
    fair_value   TEXT    -- raw string, e.g. "28.99"
"""

def create_schema(con):
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unit_activity (
            id INTEGER PRIMARY KEY,
            row_label TEXT NOT NULL,
            units TEXT NOT NULL,
            fair_value TEXT NOT NULL
        );
        """
    )
    con.commit()


def populate_base_data(con):
    """Insert the rows that appear in the scenario excerpt."""
    rows = [
        ("non-vested at beginning of year", "309", "25.08"),
        ("granted",                          "2014", "2014"),
        ("vested",                           "-306 ( 306 )", "25.04"),
        ("forfeited",                        "-3 ( 3 )",     "28.99"),
        ("non-vested at end of year",        "2014", "$ 2014"),
    ]
    con.executemany(
        "INSERT INTO unit_activity (row_label, units, fair_value) VALUES (?,?,?);",
        rows,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_base_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
