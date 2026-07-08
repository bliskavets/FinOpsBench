import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB Generator for the "Humana Inc. – Restricted Stock Activity 2007"
# -----------------------------------------------------------------------------
# The goal of this generator is to create the minimum SQLite schema and data
# required to answer the question:
#   "For the year ended December 31, 2007 what was the ratio of the shares
#    granted to the shares vested?"
#
# The information necessary to compute this ratio is contained in a single
# table that tracks the activity of restricted stock awards during 2007.  We
# therefore create a table named `restricted_stock_activity` with columns for
# the row label (e.g., "granted", "vested"), the share count, and the weighted
#-average grant-date fair value.  Only the rows relevant to the table excerpt
# provided in the scenario are inserted.
# -----------------------------------------------------------------------------

def generate_db(db_path: Path):
    """Create the SQLite database containing restricted stock activity data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema ----------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS restricted_stock_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            row_name TEXT NOT NULL,
            shares INTEGER NOT NULL,
            fair_value REAL NOT NULL
        );
        """
    )

    # Populate data ----------------------------------------------------------------
    rows = [
        ("nonvested restricted stock at december 31 2006", 1_107_455, 45.86),
        ("granted", 852_353, 63.59),
        # The source table shows "-51206 ( 51206 )" for vested; we store the
        # absolute share count (51,206) because that is what matters for the
        # ratio calculation.
        ("vested", 51_206, 56.93),
        ("forfeited", 63_624, 49.65),
        ("nonvested restricted stock at december 31 2007", 1_844_978, 53.61),
    ]

    cur.executemany(
        "INSERT INTO restricted_stock_activity (row_name, shares, fair_value) VALUES (?,?,?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Overwrite any existing file to ensure deterministic content
    if db_path.exists():
        db_path.unlink()

    generate_db(db_path)
    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
