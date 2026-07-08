import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB Generator (initial version)
# ---------------------------------------------------------------------------
# This script creates a minimal SQLite database that contains exactly the
# information required to answer the question: "what portion of the total debt
# is due within 12 months?".
#
# Schema
# ------
# debt_maturity
#   year_label        TEXT PRIMARY KEY   -- label appearing in the maturity table
#   amount_millions   REAL               -- outstanding amount in $ millions
# ---------------------------------------------------------------------------

MATURITY_DATA = [
    ("2006", 155.0),
    ("2007", 29.0),
    ("2008", 22.0),
    ("2009", 40.0),
    ("2010", 28.0),
    ("thereafter", 3163.0),
    ("total", 3437.0),
]

def build_database(db_path: str):
    """Create the SQLite database and populate it with the synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturity (
            year_label TEXT PRIMARY KEY,
            amount_millions REAL NOT NULL
        );
        """
    )

    # Clear any existing data to make the script idempotent
    cur.execute("DELETE FROM debt_maturity;")

    # Insert synthetic rows
    cur.executemany(
        "INSERT INTO debt_maturity (year_label, amount_millions) VALUES (?, ?);",
        MATURITY_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()