import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    """Create the minimal schema required for solving the task.
    We model only the data that are really needed: number of shares issued
    in a particular year and the weighted-average issuance price per share.
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS share_issuances (
            year INTEGER NOT NULL,
            shares_issued INTEGER NOT NULL,
            weighted_avg_price REAL NOT NULL,
            plan TEXT  -- e.g. 'Employee Stock Purchase Plan', kept for realism
        );
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Populate the database with synthetic but realistic data.
    Only one row is strictly necessary to answer the question, but we also add
    a few additional rows for other years to make the table look realistic.
    """
    rows = [
        # year, shares_issued, weighted_avg_price, plan_name
        (2014, 187_754, 20.85, "Employee Stock Purchase Plan"),
        (2015, 161_903, 27.57, "Employee Stock Purchase Plan"),
        # The row that contains the answer we ultimately need (year 2016)
        (2016, 165_306, 27.36, "Employee Stock Purchase Plan"),
        # Some unrelated issuance events to distract an agent
        (2016, 15_000, 55.10, "Executive Compensation Plan"),
        (2013, 238_828, 19.36, "Profit Sharing Plan"),
    ]

    conn.executemany(
        """
        INSERT INTO share_issuances (year, shares_issued, weighted_avg_price, plan)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    db_path = Path(args.output)
    if db_path.parent:
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"Synthetic finance database created at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
