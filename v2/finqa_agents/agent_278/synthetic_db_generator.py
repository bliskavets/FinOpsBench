import argparse
import sqlite3

# Data extracted from the scenario (in millions and in %)
CROSS_BORDER_TOTALS = [
    (2005, 10809.0),
    (2006, 9746.0),
    (2007, 17027.0),
]

CROSS_BORDER_PCTS = [
    (2005, 11.0),
    (2006, 9.0),
    (2007, 12.0),
]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cross_border_totals (
            year INTEGER PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cross_border_percentages (
            year INTEGER PRIMARY KEY,
            pct_of_total_assets REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR REPLACE INTO cross_border_totals(year, amount_millions) VALUES (?, ?);",
        CROSS_BORDER_TOTALS,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO cross_border_percentages(year, pct_of_total_assets) VALUES (?, ?);",
        CROSS_BORDER_PCTS,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()