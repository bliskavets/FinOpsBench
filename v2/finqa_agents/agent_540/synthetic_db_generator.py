import argparse
import sqlite3
import os

def create_db(db_path: str):
    """Create a minimal sqlite database that stores income-statement figures.

    Only the rows required for answering the current question (net sales for
    years 2003 and 2004) are inserted. More complexity will be added in the
    augmented version of the generator.
    """
    # Ensure the directory for the DB exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so generator is idempotent when re-run.
    cur.execute("DROP TABLE IF EXISTS income_statement")

    # Basic schema: one row per (year, metric)
    cur.execute(
        """
        CREATE TABLE income_statement (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL
        )
        """
    )

    # Insert the two rows that are required for the task
    rows = [
        (2004, "net sales", 1890.1),
        (2003, "net sales", 1735.5),
    ]
    cur.executemany("INSERT INTO income_statement (year, metric, value) VALUES (?, ?, ?)", rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite file")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
