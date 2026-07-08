import argparse
import sqlite3
from pathlib import Path

# Synthetic Database Generator for Contractual Obligations
# -------------------------------------------------------
# This script builds the minimal SQLite schema required to
# answer the question: "What percentage of total contractual
# obligations do capital purchase obligations make up as of
# December 30, 2017?"
#
# The resulting database will have a single table holding the
# contractual-obligation snapshot for the requested date.
# -------------------------------------------------------

def build_schema(conn: sqlite3.Connection):
    """Create table structure."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_type TEXT NOT NULL,
            total_amount_millions INTEGER NOT NULL,
            as_of_date TEXT NOT NULL
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the snapshot values from the scenario (as of 2017-12-30)."""
    data = [
        ("operating lease obligations", 1245),
        ("capital purchase obligations", 12068),
        ("other purchase obligations and commitments", 2692),
        ("tax obligations", 6120),
        ("long-term debt obligations", 42278),
        ("other long-term liabilities", 1544),
        ("total", 65947),
    ]
    conn.executemany(
        """
        INSERT INTO contractual_obligations (obligation_type, total_amount_millions, as_of_date)
        VALUES (?, ?, '2017-12-30');
        """,
        data,
    )
    conn.commit()


def generate(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        build_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic contractual obligations database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Output SQLite DB file path.")
    args = parser.parse_args()

    generate(Path(args.output))


if __name__ == "__main__":
    main()
