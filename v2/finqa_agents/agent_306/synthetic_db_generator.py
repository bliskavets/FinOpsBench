import argparse
import sqlite3
from pathlib import Path

def create_connection(db_path: str):
    """Create a database connection to the SQLite database specified by db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create tables necessary for the synthetic finance environment."""
    cur = conn.cursor()
    # Drop if exists for idempotency
    cur.execute("DROP TABLE IF EXISTS financial_metrics")
    # Simple star-schema-like single table for metrics by year
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            value_millions REAL NOT NULL
        )
        """
    )
    conn.commit()


def insert_financial_metrics(conn: sqlite3.Connection):
    """Insert the synthetic data that mirrors the scenario narrative."""
    # Data derived from the table in the scenario (values are already numeric)
    data = [
        # metric_name, 2018, 2017, 2016 (millions)
        ("net earnings including earnings attributable to redeemable and noncontrolling interests", 2163.0, 1701.1, 1736.8),
        ("depreciation and amortization", 618.8, 603.6, 608.1),
        ("after-tax earnings from joint ventures", -84.7, -85.0, -88.4),
        ("distributions of earnings from joint ventures", 113.2, 75.6, 75.1),
        ("stock-based compensation", 77.0, 95.7, 89.8),
        ("deferred income taxes", -504.3, 183.9, 120.6),
        ("pension and other postretirement benefit plan contributions", -31.8, -45.4, -47.8),
        ("pension and other postretirement benefit plan costs", 4.6, 35.7, 118.1),
        ("divestitures loss (gain)", 0.0, 13.5, -148.2),  # treat blank as 0 for 2018
        ("restructuring impairment and other exit costs", 126.0, 117.0, 107.2),
        ("changes in current assets and liabilities excluding the effects of acquisitions and divestitures", 542.1, -194.2, 298.5),
        ("other net", -182.9, -86.3, -105.6),
        ("net cash provided by operating activities", 2841.0, 2415.2, 2764.2),
    ]

    cur = conn.cursor()
    for metric_name, val_2018, val_2017, val_2016 in data:
        for year, val in [(2018, val_2018), (2017, val_2017), (2016, val_2016)]:
            cur.execute(
                "INSERT INTO financial_metrics (fiscal_year, metric_name, value_millions) VALUES (?,?,?)",
                (year, metric_name, val),
            )
    conn.commit()


def build_database(db_path: str):
    conn = create_connection(db_path)
    try:
        create_tables(conn)
        insert_financial_metrics(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    build_database(args.output)


if __name__ == "__main__":
    main()