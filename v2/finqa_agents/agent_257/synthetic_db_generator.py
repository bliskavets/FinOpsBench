import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator for the depreciation & amortization scenario.
The database contains a single table that stores the yearly depreciation and
amortization (in millions) for each geographic operating segment.
Only the rows actually needed to answer the benchmark question are inserted
(Americas, Europe and Asia Pacific for the year 2008), but the schema is
extensible so that the environment can easily be augmented later with more
segments / years.
"""

def create_db(db_path: Path):
    # Connect and enable foreign keys just in case we add more tables later.
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Table: segment_depr_amort
    # ------------------------------------------------------------------
    # Columns:
    #   id         – primary key
    #   segment    – text, geographic operating segment name (lower-case)
    #   year       – integer, fiscal year (e.g. 2008)
    #   amount_mm  – real, depreciation & amortization in millions USD
    # ------------------------------------------------------------------
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_depr_amort (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            amount_mm REAL NOT NULL,
            UNIQUE(segment, year)
        );
        """
    )

    # Insert the values needed for the task.
    data = [
        ("americas", 2008, 78.5),
        ("europe", 2008, 57.0),
        ("asia pacific", 2008, 25.6),
        # Optional: A few extra rows (could be useful later or serve as distractors)
        ("americas", 2007, 66.9),
        ("europe", 2007, 60.7),
        ("asia pacific", 2007, 22.7),
        ("americas", 2006, 56.7),
        ("europe", 2006, 46.5),
        ("asia pacific", 2006, 18.7),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO segment_depr_amort (segment, year, amount_mm) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)
    print(f"Synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()