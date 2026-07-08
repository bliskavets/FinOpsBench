import argparse
import sqlite3
from pathlib import Path

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table for proved oil & gas properties impairments
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS proved_properties_impairments (
            year INTEGER PRIMARY KEY,
            carrying_amount_before_impairment_million REAL NOT NULL,
            fair_value_million REAL NOT NULL,
            impairment_charge_million REAL NOT NULL
        );
        """
    )

    # Table for asset retirement obligation roll-forward (amounts stored in thousands)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_retirement_obligation (
            year INTEGER PRIMARY KEY,
            carrying_amount_begin_thousand REAL NOT NULL,
            carrying_amount_end_thousand REAL NOT NULL,
            current_portion_thousand REAL,
            noncurrent_portion_thousand REAL
        );
        """
    )
    conn.commit()


def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Populate proved properties impairment data for 2016-2018
    impairments = [
        (2016, 291.0,  50.0, 241.0),   # synthetic numbers just to provide noise
        (2017, 370.0, 146.0, 224.0),   # real values needed for the answer
        (2018, 139.0,  18.0, 121.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO proved_properties_impairments VALUES (?,?,?,?)",
        impairments,
    )

    # Populate asset retirement obligation roll-forward for 2016-2018
    aros = [
        # year, begin, end, current, noncurrent (all in thousands)
        (2016, 912000.0, 946000.0, 18000.0, 928000.0),  # synthetic noise
        (2017, 912926.0, 946848.0, 19259.0, 927589.0),  # real begin figure needed
        (2018, 946848.0, 954377.0, 26214.0, 928163.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO asset_retirement_obligation VALUES (?,?,?,?,?)",
        aros,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite file")
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()