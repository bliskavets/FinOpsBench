import argparse
import sqlite3
from pathlib import Path

def create_schema_and_data(conn):
    cur = conn.cursor()

    # Create a table that stores financial statement snapshots for legal entities.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entity_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_name TEXT NOT NULL,
            statement_date TEXT NOT NULL,   -- ISO date e.g. 2008-12-31
            assets_million REAL NOT NULL,
            liabilities_million REAL NOT NULL
        );
        """
    )

    # Insert the minimal set of rows necessary to answer the question.
    # The real disclosure only gave combined figures, but in this synthetic
    # environment we split the amounts between the two entities so that
    # the agent will need to aggregate them again.
    data_rows = [
        ("Juniperus", "2008-12-31", 70.0, 12.0),   # synthetic split
        ("JCHL",      "2008-12-31", 51.0, 10.0)    # synthetic split
    ]

    cur.executemany(
        """
        INSERT INTO entity_financials (entity_name, statement_date, assets_million, liabilities_million)
        VALUES (?, ?, ?, ?);
        """,
        data_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for Juniperus/JCHL scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh every time
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema_and_data(conn)
        print(f"Synthetic database successfully created at {db_path}.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
