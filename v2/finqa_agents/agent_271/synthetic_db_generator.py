import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create an SQLite database with the minimal schema/data required for the task."""
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists for idempotency
    cur.execute("DROP TABLE IF EXISTS employee_counts")

    # Basic schema: each row captures a head-count figure for a company + employment type
    cur.execute(
        """
        CREATE TABLE employee_counts (
            company_name TEXT NOT NULL,
            employment_type TEXT NOT NULL,  -- e.g. full_time, part_time, or aggregate markers
            headcount     INTEGER           -- NULL means not reported / not applicable
        );
        """
    )

    # Core records needed to answer the question
    records = [
        ("entergy gulf states", "full_time", 1641),
        ("total", "full_time", 14235)
    ]

    # Insert the core records
    cur.executemany(
        "INSERT INTO employee_counts (company_name, employment_type, headcount) VALUES (?, ?, ?)",
        records,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()