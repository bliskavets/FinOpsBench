import argparse
import sqlite3

"""
This script generates a **minimal** synthetic finance SQLite database that is just
sufficient to answer the question:
    "considering the capital expenditures on a gaap basis , what was the percentual
     decrease observed in 2016 in comparison with 2015?"

Schema
------
capital_expenditures
    year        INTEGER  -- fiscal year the expenditure relates to
    basis_type  TEXT     -- 'GAAP' or 'Non-GAAP' (room for extension later)
    amount      REAL     -- expenditure amount in millions USD

Only the GAAP rows for 2015 and 2016 are strictly necessary, but we also add the
2014 GAAP row plus a couple of non-GAAP rows so that the table looks realistic.
"""

def create_schema(conn):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            year        INTEGER NOT NULL,
            basis_type  TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (year, basis_type)
        );
        """
    )
    conn.commit()


def populate_data(conn):
    data = [
        # year,  basis_type, amount (in millions USD)
        (2014, "GAAP", 1360.7),
        (2015, "GAAP", 1304.4),
        (2016, "GAAP", 1055.8),
        # A few extra rows that are not strictly needed but make the DB realistic
        (2014, "Non-GAAP", 1563.6),
        (2015, "Non-GAAP", 1678.4),
        (2016, "Non-GAAP", 1083.0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO capital_expenditures(year, basis_type, amount) VALUES (?,?,?);",
        data,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()