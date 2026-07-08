import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a SQLite database that contains the minimum set of data
    needed to answer the question about the proportion of 2009
    contractual obligations attributable to maturities of long-term debt.
    """

    # Connect to the SQLite database (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")

    # Create a table that stores the obligations by category and year
    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            category TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL
        )
        """
    )

    # Data from the scenario (amounts are in millions)
    data = [
        # year, category, amount
        (2008, "maturities of long-term debt", 267),
        (2009, "maturities of long-term debt", 1300),
        (2010, "maturities of long-term debt", 1069),
        (2011, "maturities of long-term debt", 396),
        (2012, "maturities of long-term debt", 532),
        (9999, "maturities of long-term debt", 3056),  # using 9999 to represent "thereafter"

        (2008, "debt obligations with right of offset", 2013),
        (2009, "debt obligations with right of offset", 2013),
        (2010, "debt obligations with right of offset", 2013),
        (2011, "debt obligations with right of offset", 2013),
        (2012, "debt obligations with right of offset", 2013),
        (9999, "debt obligations with right of offset", 5000),

        (2008, "lease obligations", 136),
        (2009, "lease obligations", 116),
        (2010, "lease obligations", 101),
        (2011, "lease obligations", 84),
        (2012, "lease obligations", 67),
        (9999, "lease obligations", 92),

        (2008, "purchase obligations", 1953),
        (2009, "purchase obligations", 294),
        (2010, "purchase obligations", 261),
        (2011, "purchase obligations", 235),
        (2012, "purchase obligations", 212),
        (9999, "purchase obligations", 1480),

        (2008, "total", 2356),
        (2009, "total", 1710),
        (2010, "total", 1431),
        (2011, "total", 715),
        (2012, "total", 811),
        (9999, "total", 9628),
    ]

    # Insert the data
    cur.executemany(
        "INSERT INTO contractual_obligations (year, category, amount) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)


if __name__ == "__main__":
    main()
