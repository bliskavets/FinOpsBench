import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a SQLite database with the minimal structure needed to answer the
    question about sour crude percentages for 2012 and 2011.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent
    cur.execute("DROP TABLE IF EXISTS us_crude_condensate_sour_pct")

    # Create table
    cur.execute(
        """
        CREATE TABLE us_crude_condensate_sour_pct (
            year INTEGER PRIMARY KEY,
            percentage INTEGER NOT NULL
        )
        """
    )

    # Insert synthetic rows for the years we care about (plus 2010 for realism)
    rows = [
        (2012, 37),  # 37% in 2012
        (2011, 58),  # 58% in 2011
        (2010, 68),  # 68% in 2010 – not strictly needed but useful context
    ]
    cur.executemany("INSERT INTO us_crude_condensate_sour_pct (year, percentage) VALUES (?, ?)", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    db_file = Path(args.output)
    # Ensure parent directory exists
    if db_file.parent.exists():
        db_file.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_file)
