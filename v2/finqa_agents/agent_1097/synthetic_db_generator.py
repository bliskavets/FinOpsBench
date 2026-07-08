import argparse
import os
import sqlite3


def create_connection(db_path: str):
    """Create a SQLite connection (overwrites if file already exists)."""
    # Remove existing db if any to guarantee deterministic fresh state
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    return conn


def create_schema(conn: sqlite3.Connection):
    """Create tables needed for the basic environment."""
    cur = conn.cursor()

    # Table that stores the list of metric names (e.g., interest income, other income, etc.)
    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Table with metric values per fiscal year (amount is in millions)
    cur.execute(
        """
        CREATE TABLE yearly_metrics (
            metric_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic data required to answer the question."""
    cur = conn.cursor()

    # Insert the three metrics from the scenario's table
    metrics = [
        "interest income",
        "other income (expense) net",
        "total other income and expense",
    ]
    for name in metrics:
        cur.execute("INSERT INTO metrics(metric_name) VALUES (?)", (name,))

    # Map from metric name to values by year (amounts are already in millions)
    data = {
        "interest income": {2008: 653, 2007: 647, 2006: 394},
        "other income (expense) net": {2008: -33, 2007: -48, 2006: -29},
        "total other income and expense": {2008: 620, 2007: 599, 2006: 365},
    }

    # Insert yearly values
    for metric_name, yearly_vals in data.items():
        # Get metric_id
        cur.execute("SELECT id FROM metrics WHERE metric_name = ?", (metric_name,))
        metric_id = cur.fetchone()[0]
        for year, amount in yearly_vals.items():
            cur.execute(
                """
                INSERT INTO yearly_metrics(metric_id, fiscal_year, amount_millions)
                VALUES (?, ?, ?)
                """,
                (metric_id, year, amount),
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
