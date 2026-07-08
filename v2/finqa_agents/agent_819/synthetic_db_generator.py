import sqlite3
import argparse

# Synthetic DB generator for the basic environment (step 2)
# The DB only contains the information strictly necessary to answer the
# question about total interest income for 2011 and 2012.

def create_db(path: str):
    """Create an SQLite DB with a single table for interest income."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it exists so that the script is idempotent
    cur.execute("DROP TABLE IF EXISTS interest_income")

    # Create the minimal table
    cur.execute(
        """
        CREATE TABLE interest_income (
            year INTEGER PRIMARY KEY,
            amount REAL -- values are already expressed in millions
        )
        """
    )

    # Insert the two rows needed for the task
    interest_income_rows = [
        (2011, 37.8),  # 2011 interest income (in millions)
        (2012, 29.5),  # 2012 interest income (in millions)
    ]
    cur.executemany("INSERT INTO interest_income(year, amount) VALUES(?, ?)", interest_income_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()