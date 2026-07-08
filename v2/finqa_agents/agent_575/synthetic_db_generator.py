import argparse
import sqlite3
from pathlib import Path


TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS reinsurance_premiums (
    year INTEGER PRIMARY KEY,
    direct_amount INTEGER NOT NULL,
    ceded_amount INTEGER NOT NULL,
    assumed_amount INTEGER NOT NULL,
    net_amount INTEGER NOT NULL,
    pct_assumed_to_net REAL NOT NULL
);
"""

# Hard-coded synthetic data mirroring the numbers present in the scenario
DATA_ROWS = [
    (2010, 15780, 5792, 3516, 13504, 0.26),
    (2009, 15415, 5943, 3768, 13240, 0.28),
    (2008, 16087, 6144, 3260, 13203, 0.25),
]


def build_database(db_path: Path):
    """Create the SQLite database and populate it with the synthetic data."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.executescript(TABLE_SCHEMA)
        # Clear any existing data to keep the script idempotent
        cur.execute("DELETE FROM reinsurance_premiums")
        cur.executemany(
            """
            INSERT INTO reinsurance_premiums (year, direct_amount, ceded_amount, assumed_amount, net_amount, pct_assumed_to_net)
            VALUES (?, ?, ?, ?, ?, ?)""",
            DATA_ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the financial scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
