import argparse
import sqlite3
from pathlib import Path


def create_db(db_path: Path):
    """Create a minimal SQLite database holding share count information necessary
    to derive the answer for the current task.
    """
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop table if it already exists to keep the generator idempotent
        cur.execute("DROP TABLE IF EXISTS share_metrics")

        # A generic table that can hold various share-related yearly metrics
        cur.execute(
            """
            CREATE TABLE share_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                metric TEXT NOT NULL,
                value REAL NOT NULL
            )
            """
        )

        # Populate essential rows for the task
        rows = [
            # Metric of interest
            (2006, "weighted_avg_shares_diluted", 245.4),
            (2007, "weighted_avg_shares_diluted", 237.5),
            (2008, "weighted_avg_shares_diluted", 228.3),
            # A few distractor metrics/years to avoid trivial hard-coding later
            (2006, "weighted_avg_shares_basic", 243.0),
            (2007, "weighted_avg_shares_basic", 235.5),
            (2008, "weighted_avg_shares_basic", 227.3),
            (2007, "dilutive_stock_options_effect", 2.0),
            (2008, "dilutive_stock_options_effect", 1.0),
        ]
        cur.executemany(
            "INSERT INTO share_metrics (year, metric, value) VALUES (?, ?, ?)", rows
        )
        conn.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate a synthetic SQLite DB with share metrics necessary for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)
