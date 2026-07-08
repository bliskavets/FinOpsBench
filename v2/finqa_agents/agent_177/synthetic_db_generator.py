import argparse
import sqlite3
from pathlib import Path

def generate_db(db_path: str):
    """Generate a minimal synthetic finance database containing average federal funds rates
    for several years. The question we care about involves 2009 and 2008, but we add
    a few additional years as distractors so that an agent cannot trivially assume the
    table only contains the two relevant rows.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to allow re-generation
    cur.execute("DROP TABLE IF EXISTS federal_funds_rates")
    # Create the table
    cur.execute(
        """
        CREATE TABLE federal_funds_rates (
            year INTEGER PRIMARY KEY,
            avg_rate_percent REAL -- stored as percentage, e.g., 1.94 for 1.94%
        )
        """
    )

    # Insert data: include relevant years and some distractor data
    data = [
        (2006, 4.97),
        (2007, 5.02),
        (2008, 1.94),  # relevant
        (2009, 0.16),  # relevant
        (2010, 0.18),
        (2011, 0.10),
    ]
    cur.executemany("INSERT INTO federal_funds_rates (year, avg_rate_percent) VALUES (?, ?)", data)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite db file")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
