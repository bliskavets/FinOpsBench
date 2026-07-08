import argparse
import sqlite3
from pathlib import Path


def create_connection(db_path: Path):
    """Create a connection to the SQLite database (and file) located at db_path."""
    conn = sqlite3.connect(db_path)
    return conn


def build_schema(conn: sqlite3.Connection):
    """Create the schema required for the financial warranty-reserve scenario."""
    cur = conn.cursor()
    # Drop if exists for idempotency
    cur.execute("DROP TABLE IF EXISTS warranty_reserve_yearly")

    # Schema with several fields, although not all are needed immediately.  
    cur.execute(
        """
        CREATE TABLE warranty_reserve_yearly (
            year                INTEGER PRIMARY KEY,
            balance_start       REAL,
            warranty_expense    REAL,
            warranty_claims     REAL,
            business_acquisitions REAL,
            balance_end         REAL
        )
        """
    )
    conn.commit()


def seed_data(conn: sqlite3.Connection):
    """Insert the synthetic rows necessary to answer the question."""
    # Data extracted from the scenario’s table (figures are in thousands)
    data_rows = [
        {
            "year": 2009,
            "balance_start": 540.0,
            "warranty_expense": 5033.0,
            "warranty_claims": -4969.0,
            "business_acquisitions": None,
            "balance_end": 604.0,
        },
        {
            "year": 2010,
            "balance_start": 604.0,  # Ending 2009 becomes starting 2010
            "warranty_expense": 9351.0,
            "warranty_claims": -8882.0,
            "business_acquisitions": 990.0,
            "balance_end": 2063.0,
        },
    ]

    cur = conn.cursor()
    for row in data_rows:
        cur.execute(
            """
            INSERT INTO warranty_reserve_yearly (
                year, balance_start, warranty_expense, warranty_claims, business_acquisitions, balance_end
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                row["year"],
                row["balance_start"],
                row["warranty_expense"],
                row["warranty_claims"],
                row["business_acquisitions"],
                row["balance_end"],
            ),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the warranty reserve scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    if db_path.parent != Path("."):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    build_schema(conn)
    seed_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
