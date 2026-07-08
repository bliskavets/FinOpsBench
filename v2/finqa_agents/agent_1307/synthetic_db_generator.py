import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic Database Generator (Step 2)
# ---------------------------------------------------------------------------
# This script creates a minimal SQLite database containing just enough
# information to compute the company’s share of the value of the 521 Fifth
# Avenue acquisition.
# ---------------------------------------------------------------------------
# Database design (minimal version):
#   Table: acquisitions
#     id               INTEGER  PRIMARY KEY
#     property_name    TEXT     (e.g. "521 fifth avenue")
#     valuation_million REAL    (total valuation of the consolidated interest in millions USD)
#     interest_percent  REAL    (percentage economic interest acquired by the company)
# ---------------------------------------------------------------------------
# Only a single row is strictly necessary to answer the question, but the
# schema leaves room for additional rows that may be added later (in the
# augmented version).
# ---------------------------------------------------------------------------


def generate_db(db_path: str):
    """Creates the SQLite database and populates it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY,
            property_name TEXT NOT NULL,
            valuation_million REAL NOT NULL,
            interest_percent REAL NOT NULL
        );
        """
    )

    # Clear any existing rows (so repeated runs overwrite deterministically).
    cur.execute("DELETE FROM acquisitions;")

    # Insert the key record for 521 Fifth Avenue.
    cur.execute(
        """
        INSERT INTO acquisitions (property_name, valuation_million, interest_percent)
        VALUES (?, ?, ?);
        """,
        (
            "521 fifth avenue",
            245.7,   # valuation in million USD
            49.9     # percent interest acquired
        ),
    )

    # Commit and close.
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for step 2.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()