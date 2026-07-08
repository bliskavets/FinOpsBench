import argparse
import sqlite3

# Numeric data taken from the contractual-obligations table that appears in the
# scenario description.  All figures are in millions of U.S. dollars.
DATA = [
    (
        "operating lease obligations",
        1245,
        215,
        348,
        241,
        441,
    ),
    (
        "capital purchase obligations",
        12068,
        9689,
        2266,
        113,
        2014,
    ),
    (
        "other purchase obligations and commitments",
        2692,
        1577,
        1040,
        55,
        20,
    ),
    (
        "tax obligations",
        6120,
        490,
        979,
        979,
        3672,
    ),
    (
        "long-term debt obligations",
        42278,
        1495,
        5377,
        8489,
        26917,
    ),
    (
        "other long-term liabilities",
        1544,
        799,
        422,
        190,
        133,
    ),
    (
        "total",
        65947,
        14265,
        10432,
        10067,
        31183,
    ),
]


def create_schema(cursor):
    """Creates the database schema necessary for the task."""
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            total REAL,
            less_than_1_year REAL,
            between_1_and_3_years REAL,
            between_3_and_5_years REAL,
            more_than_5_years REAL
        );
        """
    )


def populate_data(cursor):
    """Populates the table with synthetic data representing the scenario."""
    cursor.executemany(
        """
        INSERT OR REPLACE INTO obligations (
            name,
            total,
            less_than_1_year,
            between_1_and_3_years,
            between_3_and_5_years,
            more_than_5_years
        ) VALUES (?,?,?,?,?,?);
        """,
        DATA,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()