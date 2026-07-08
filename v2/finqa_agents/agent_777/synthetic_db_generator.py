import argparse
import sqlite3
from pathlib import Path

# -----------------------------
# Synthetic DB Generator (step 2)
# -----------------------------
# This script builds a minimal sqlite database that is able to answer the
# question: "what are the natural gas prices as a percentage of wti oil prices
# in 2017?"  
#
# A single table, `energy_prices`, is created with the following schema:
#     id         INTEGER PRIMARY KEY
#     year       INTEGER (e.g., 2017)
#     commodity  TEXT     (e.g., "WTI_OIL" or "NATURAL_GAS")
#     price      REAL     (numerical price)
#
# The rows for the years 2015-2017 are populated so that tools can later query
# both commodities for 2017 and compute the requested percentage.

ENERGY_PRICE_DATA = [
    # year, commodity, price
    (2015, "WTI_OIL", 48.66),
    (2016, "WTI_OIL", 43.29),
    (2017, "WTI_OIL", 50.80),
    (2015, "NATURAL_GAS", 2.62),
    (2016, "NATURAL_GAS", 2.52),
    (2017, "NATURAL_GAS", 2.99),
]

def build_database(db_path: Path):
    """Create the sqlite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists for idempotency during repeated runs.
    cur.execute("DROP TABLE IF EXISTS energy_prices")

    # Create the table.
    cur.execute(
        """
        CREATE TABLE energy_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            commodity TEXT NOT NULL,
            price REAL NOT NULL
        )
        """
    )

    # Insert synthetic rows.
    cur.executemany(
        "INSERT INTO energy_prices (year, commodity, price) VALUES (?, ?, ?)",
        ENERGY_PRICE_DATA,
    )

    # Commit changes and close connection.
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic sqlite database for financial QA tasks."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database should be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()