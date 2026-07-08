import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator.py
# -----------------------------------------------------------------------------
# This script creates a very small SQLite database that contains exactly the
# information required to compute the percentage change in share-based
# compensation expense (net of tax) between 2011 and 2012.  We purposefully keep
# the schema compact at this stage; a richer, more distracting schema will be
# introduced later in the *augmented* version.
# -----------------------------------------------------------------------------
# Schema
#   Table: share_based_compensation
#       year               INTEGER PRIMARY KEY
#       total_expense_net  REAL    -- in millions of USD
#       total_expense_pre  REAL    -- pre-tax amount (included for realism but
#                                     not needed to answer the question)
# -----------------------------------------------------------------------------
# The values below are transcribed from the markdown table that appears in the
# scenario description (rounded to one decimal to match the source):
#   Year   Net-of-tax   Pre-tax
#   2013      32.9        48.5
#   2012      38.4        55.0
#   2011      42.7        60.5
# -----------------------------------------------------------------------------

def create_database(db_path: Path) -> None:
    """Create the SQLite database and populate it with the synthetic data."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop table if it exists (idempotent generation)
        cur.execute("DROP TABLE IF EXISTS share_based_compensation;")

        # Create the table
        cur.execute(
            """
            CREATE TABLE share_based_compensation (
                year               INTEGER PRIMARY KEY,
                total_expense_net  REAL NOT NULL,
                total_expense_pre  REAL NOT NULL
            );
            """
        )

        # Insert the rows
        data = [
            (2013, 32.9, 48.5),
            (2012, 38.4, 55.0),
            (2011, 42.7, 60.5),
        ]
        cur.executemany(
            "INSERT INTO share_based_compensation (year, total_expense_net, total_expense_pre) VALUES (?, ?, ?);",
            data,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be saved.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
