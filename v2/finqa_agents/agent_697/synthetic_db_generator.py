import argparse
import sqlite3
from pathlib import Path

# Values derived from the scenario table
DATA_ROWS = [
    # year, spot_price_cap, average_spot_rate
    (2014, 822, 689),
    (2015, 388, 287),
    (2016, 423, 94),
    (2017, 534, None),  # 2017 average spot rate was not provided in the scenario
]

def create_database(db_path: Path):
    """Create a SQLite DB that stores spot‐price information."""

    if db_path.exists():
        db_path.unlink()  # start from a clean slate each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table that will be sufficient to answer the question
    cur.execute(
        """
        CREATE TABLE spot_prices (
            year                INTEGER PRIMARY KEY,
            spot_price_cap      REAL,
            average_spot_rate   REAL
        );
        """
    )

    cur.executemany(
        "INSERT INTO spot_prices (year, spot_price_cap, average_spot_rate) VALUES (?, ?, ?);",
        DATA_ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be generated",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)


if __name__ == "__main__":
    main()
