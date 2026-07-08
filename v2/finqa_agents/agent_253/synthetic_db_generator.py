import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic database generator for the “Projected Benefit Payments” scenario.
# -----------------------------------------------------------------------------
# This script builds the *minimal* schema required to answer the question:
#   "Considering the international projected benefit payments, what is the
#    average yearly projection of the 2025-2029 period?"
#
# The schema is intentionally simple at this stage – just one table that keeps
# the projected benefit payments broken down by geographical region and the
# covered period (start & end years).  Later, in the augmented version, we will
# make the structure more sophisticated.
# -----------------------------------------------------------------------------

DATA = [
    # region, start_year, end_year, amount (USD-millions), currency
    ("US",            2020, 2020, 166.8, "USD"),
    ("US",            2021, 2021, 160.0, "USD"),
    ("US",            2022, 2022, 166.0, "USD"),
    ("US",            2023, 2023, 170.1, "USD"),
    ("US",            2024, 2024, 174.1, "USD"),
    ("US",            2025, 2029, 919.9, "USD"),

    ("International", 2020, 2020,  47.9, "USD"),
    ("International", 2021, 2021,  49.1, "USD"),
    ("International", 2022, 2022,  50.1, "USD"),
    ("International", 2023, 2023,  54.3, "USD"),
    ("International", 2024, 2024,  58.0, "USD"),
    ("International", 2025, 2029, 308.3, "USD"),
]


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS projected_payments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            region      TEXT NOT NULL,
            start_year  INTEGER NOT NULL,
            end_year    INTEGER NOT NULL,
            amount      REAL    NOT NULL,   -- in millions
            currency    TEXT    NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_payments_region_year
            ON projected_payments(region, start_year, end_year);
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the hard-coded dataset representing the scenario."""
    conn.executemany(
        """
        INSERT INTO projected_payments (region, start_year, end_year, amount, currency)
        VALUES (?, ?, ?, ?, ?)
        """,
        DATA,
    )
    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    # Clear existing data (if any) to ensure idempotency.
    conn.execute("DELETE FROM projected_payments;")
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to create the SQLite database")
    args = parser.parse_args()

    main(args.output)