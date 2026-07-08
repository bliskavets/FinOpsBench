import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator (initial version)
# -----------------------------------------------------------------------------
# This script builds the minimal database schema and seeds the rows that are
# strictly necessary to answer the question:
#   "what is the growth rate in the common stock price from the highest price
#    during quarter ended september 31 of 2005 to the highest price during
#    quarter ended september 31 of 2006?"
# -----------------------------------------------------------------------------
# A single table (stock_prices) is enough:
#   year        INTEGER  – calendar year of the record
#   quarter     TEXT     – descriptive label (e.g., "quarter ended september 30")
#   high_price  REAL     – highest trading price within the quarter
#   low_price   REAL     – lowest trading price within the quarter (included for
#                          completeness although it is not needed for the task)
# -----------------------------------------------------------------------------

SEED_ROWS = [
    # Year 2004
    (2004, "quarter ended march 31",      13.12,  9.89),
    (2004, "quarter ended june 30",        16.00, 11.13),
    (2004, "quarter ended september 30",   15.85, 13.10),
    (2004, "quarter ended december 31",    18.75, 15.19),
    # Year 2005
    (2005, "quarter ended march 31",      19.28, 17.30),
    (2005, "quarter ended june 30",        21.16, 16.28),
    (2005, "quarter ended september 30",   25.20, 20.70),  # <- needed (high)
    (2005, "quarter ended december 31",    28.33, 22.73),
    # Year 2006
    (2006, "quarter ended march 31",      35.28, 28.30),
    (2006, "quarter ended june 30",        37.16, 30.28),
    (2006, "quarter ended september 30",   40.05, 32.70),  # <- needed (high)
    (2006, "quarter ended december 31",    42.33, 34.73),
]


def build_database(path: str):
    """(Re)creates the SQLite database with the synthetic schema and data."""
    # Connect and wipe any existing DB
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists (idempotency)
    cur.execute("DROP TABLE IF EXISTS stock_prices")

    # Create schema
    cur.execute(
        """
        CREATE TABLE stock_prices (
            year        INTEGER NOT NULL,
            quarter     TEXT    NOT NULL,
            high_price  REAL    NOT NULL,
            low_price   REAL    NOT NULL,
            PRIMARY KEY (year, quarter)
        )
        """
    )

    # Insert seed rows
    cur.executemany(
        "INSERT INTO stock_prices (year, quarter, high_price, low_price) VALUES (?, ?, ?, ?)",
        SEED_ROWS,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database created at: {args.output}")