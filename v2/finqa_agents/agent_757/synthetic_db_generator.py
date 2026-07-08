import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a minimal SQLite database that models common share purchase and
    re-issuance activity for several fiscal years.  The schema purposefully
    contains only the information required to compute the net purchase of
    common shares for a particular year (2018 in our evaluation scenario),
    yet it is generic enough to handle other years should additional tests
    be added later.
    """

    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Ensure idempotency when re-running the generator
    cur.execute("DROP TABLE IF EXISTS common_share_activity")

    # Schema: one row per fiscal year
    cur.execute(
        """
        CREATE TABLE common_share_activity (
            year INTEGER PRIMARY KEY,
            purchased_millions REAL NOT NULL,
            reissued_millions REAL NOT NULL
        )
        """
    )

    # Populate with synthetic data extracted from the scenario narrative.
    # Only a handful of years are needed; we include another year to avoid
    # single-row edge-cases and to make the environment slightly less trivial.
    data = [
        (2016, 8.2, 3.1),   # synthetic, not used for the main answer
        (2017, 6.6, 5.5),   # appears in the narrative but not requested
        (2018, 15.1, 2.6),  # year of interest
    ]

    cur.executemany(
        "INSERT INTO common_share_activity (year, purchased_millions, reissued_millions) VALUES (?, ?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for share activity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
