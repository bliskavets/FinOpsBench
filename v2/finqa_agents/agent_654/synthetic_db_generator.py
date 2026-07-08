import argparse
import sqlite3
import os


def create_wholesale_doors_table(con):
    """Create the table that stores number of doors per geography."""
    cur = con.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS wholesale_doors (
            location TEXT PRIMARY KEY,
            doors INTEGER NOT NULL
        );
        """
    )

    # Remove any pre-existing rows to make the generator idempotent
    cur.execute("DELETE FROM wholesale_doors;")

    # Insert the synthetic data needed for the task
    data = [
        ("united states and canada", 4402),
        ("europe", 4421),
        ("japan", 117),
    ]
    cur.executemany("INSERT INTO wholesale_doors (location, doors) VALUES (?, ?);", data)
    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the task")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create/connect database
    con = sqlite3.connect(args.output)
    try:
        create_wholesale_doors_table(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()