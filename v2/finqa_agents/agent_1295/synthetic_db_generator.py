import argparse
import sqlite3
from pathlib import Path

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table for business segments
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Table that stores goodwill balances by year and segment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS goodwill_balances(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            segment_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert segments
    segments = ["IAN", "CMG"]
    for s in segments:
        cur.execute("INSERT OR IGNORE INTO segments(name) VALUES (?)", (s,))

    # Fetch segment ids for reference
    cur.execute("SELECT id, name FROM segments")
    seg_map = {name: seg_id for seg_id, name in cur.fetchall()}

    # Insert goodwill balances (amounts in millions)
    data = [
        # year, segment, amount
        (2007, "IAN", 2789.7),
        (2007, "CMG", 441.9),
        (2008, "IAN", 2790.0),
        (2008, "CMG", 430.9),
        (2009, "IAN", 2885.6),
        (2009, "CMG", 435.4),
    ]
    for year, seg_name, amount in data:
        cur.execute(
            "INSERT INTO goodwill_balances(year, segment_id, amount) VALUES (?,?,?)",
            (year, seg_map[seg_name], amount),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=str, default="synthetic_finance.db")
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
