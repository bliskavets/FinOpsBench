import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite database with the minimal schema needed for the task.

    Schema:
        financial_metrics(year TEXT,
                          metric TEXT,
                          value REAL,
                          unit TEXT)
            – stores the absolute values for different metrics and years.

        revenue_variances(metric TEXT,
                          variance REAL,
                          unit TEXT)
            – stores year-over-year variance figures for specific metrics.
    """

    # Remove the DB if it already exists so that running the generator twice
    # produces a clean database each time.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            year TEXT NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE revenue_variances (
            metric TEXT PRIMARY KEY,
            variance REAL NOT NULL,
            unit TEXT NOT NULL
        );
        """
    )

    # Insert the necessary rows based on the scenario
    financial_rows = [
        ("2009", "net_revenue", 485.1, "million"),
        ("2010", "net_revenue", 540.2, "million"),
    ]
    cur.executemany(
        "INSERT INTO financial_metrics (year, metric, value, unit) VALUES (?, ?, ?, ?);",
        financial_rows,
    )

    variance_rows = [
        ("net_wholesale_revenue", 27.7, "million"),
    ]
    cur.executemany(
        "INSERT INTO revenue_variances (metric, variance, unit) VALUES (?, ?, ?);",
        variance_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic financial SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
