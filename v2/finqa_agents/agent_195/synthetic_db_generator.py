import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Main table holding the summary of NOL (Net Operating Loss) carry-forwards
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_loss_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            as_of_date TEXT NOT NULL,              -- balance-sheet date (ISO format)
            total_loss_billion REAL NOT NULL,      -- total net federal & state NOL (in billions)
            option_related_billion REAL NOT NULL   -- portion related to employee stock-option exercises (in billions)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert a few years of data. Only 2010 is required for the task but extra rows add realism."""
    data = [
        ("2009-12-31", 1.15, 0.28),   # synthetic prior year values
        ("2010-12-31", 1.20, 0.30),   # values needed to compute the 25% figure
        ("2011-12-31", 1.25, 0.32)    # synthetic subsequent year values
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO operating_loss_summary (as_of_date, total_loss_billion, option_related_billion)
        VALUES (?, ?, ?);
        """,
        data,
    )
    conn.commit()


def main(output_path: str):
    # Ensure the parent directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the synthetic SQLite DB will be stored",
    )
    args = parser.parse_args()
    main(args.output)
