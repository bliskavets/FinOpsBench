import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a minimal SQLite database that contains just enough data to
    compute the percentage change in net cash used in financing activities
    between 2006 and 2007.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to allow re-runs of the script
    cur.execute("DROP TABLE IF EXISTS financing_activities;")

    # Schema: one row per fiscal year, expressed in millions of dollars (signed)
    cur.execute(
        """
        CREATE TABLE financing_activities (
            year INTEGER PRIMARY KEY,
            net_cash_used REAL NOT NULL  -- signed value, in millions USD
        );
        """
    )

    # Insert the relevant rows
    data = [
        (2005, -3625),  # not strictly needed but makes the table look realistic
        (2006, -2061),
        (2007, -2547),
    ]
    cur.executemany(
        "INSERT INTO financing_activities (year, net_cash_used) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    db_path = Path(args.output)

    # Ensure parent directory exists if a path with directories is provided
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
