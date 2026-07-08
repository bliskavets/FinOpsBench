import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic Database Generator (initial version)
# -----------------------------------------------------------------------------
# The simple schema is designed ONLY with the entities that are strictly
# necessary to answer the question:
#     "what was the percentage change in operating income from 2005 to 2006?"
# Therefore, we only model the operating income values per year for the
# Transaction Processing Services segment.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"

OPERATING_INCOME_DATA = [
    # (year, value)
    (2004, 71336.0),
    (2005, 123715.0),
    (2006, 302644.0),
]


def build_schema(cur):
    """Create the minimal schema required for the task."""
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_financials (
            segment TEXT NOT NULL,
            metric  TEXT NOT NULL,
            year    INTEGER NOT NULL,
            value   REAL NOT NULL,
            PRIMARY KEY (segment, metric, year)
        );
        """
    )


def populate_data(cur):
    """Insert the operating income data for the Transaction Processing Services segment."""
    for year, value in OPERATING_INCOME_DATA:
        cur.execute(
            """
            INSERT OR REPLACE INTO segment_financials (segment, metric, year, value)
            VALUES (?, ?, ?, ?);
            """,
            ("transaction_processing_services", "operating_income", year, value),
        )


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the QA task")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the generated SQLite database will be stored (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    db_path = args.output

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()
    print(f"Synthetic finance database generated and saved to: {db_path}")


if __name__ == "__main__":
    main()
