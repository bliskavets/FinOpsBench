import argparse
import sqlite3
import os


def generate_db(db_path: str):
    """Create a sqlite database with financial metrics necessary to answer the question."""

    # Remove existing db for idempotency during regeneration
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create a simple table that keeps the metric name and its numeric value
    cur.execute(
        """
        CREATE TABLE finance_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL,
            metric_value REAL NOT NULL
        );
        """
    )

    # Data derived from the scenario's table
    data = [
        ("operating rental properties", 602011),
        ("undeveloped land", 154300),
        ("total real estate investments", 756311),
        ("other assets", 10478),
        ("lease related intangible assets", 86047),
        ("goodwill", 14722),
        ("total assets acquired", 867558),
        ("debt assumed", -148527),
        ("other liabilities assumed", -5829),
        ("purchase price net of assumed liabilities", 713202),
    ]

    cur.executemany(
        "INSERT INTO finance_metrics (metric_name, metric_value) VALUES (?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database file to create.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()