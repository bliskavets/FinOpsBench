import argparse
import sqlite3
from pathlib import Path

def create_db(db_path: Path):
    """Create a synthetic finance database that models securitization proceeds and
    other (distracting) cash-flow metrics for several years. The schema is kept
    intentionally simple for now – later steps will augment it.
    """
    if db_path.exists():
        db_path.unlink()  # always start from a clean slate

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # One central table that stores different cash-flow metrics by year.
    cur.execute(
        """
        CREATE TABLE cash_flow_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL,
            yr INTEGER NOT NULL,
            amount_bil REAL NOT NULL    -- stored in billions of dollars
        )
        """
    )

    # Insert the few rows that are strictly required to answer the target question.
    # "metric_name" is stored in lower case for easier matching later on.
    data_needed = [
        ("proceeds from new securitizations", 2008, 1.2),
        ("proceeds from new securitizations", 2007, 10.5),
    ]

    # Add some distraction rows so that the DB is not trivially small.
    distraction = [
        ("proceeds from new securitizations", 2006, 20.14),
        ("cash flows received on retained interests and other net cash flows", 2008, 0.5),
        ("cash flows received on retained interests and other net cash flows", 2007, 20.14),
        ("cash flows received on retained interests and other net cash flows", 2006, 20.14),
    ]

    cur.executemany(
        "INSERT INTO cash_flow_metrics (metric_name, yr, amount_bil) VALUES (?, ?, ?)",
        data_needed + distraction,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
