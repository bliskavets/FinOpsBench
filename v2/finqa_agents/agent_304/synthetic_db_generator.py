import argparse
import sqlite3
import os

"""
Synthetic database generator for the finance scenario.
Creates a SQLite database that contains just enough data to answer the question:
"At December 2009 what was the annual anticipated unrecognized compensation cost related to unvested stock awards (in billions)?"

The annual anticipated cost is computed as
    total_unrecognized_cost_billion / recognition_period_years
for the report dated 2009-12-31.

The database therefore stores the two inputs needed for the calculation so that
tools can read them later.
"""

def generate_db(path: str):
    # Remove any existing database so that the script is idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1. Create the table ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE unrecognized_compensation (
            report_date TEXT PRIMARY KEY,
            total_cost_billion REAL NOT NULL,
            recognition_period_years REAL NOT NULL
        );
        """
    )

    # 2. Insert the data that will be needed for the answer ------------------
    #   December 31 2009 → $1.6 billion total cost, to be recognized over 1.3 years
    cur.execute(
        """
        INSERT INTO unrecognized_compensation (report_date, total_cost_billion, recognition_period_years)
        VALUES (?, ?, ?)
        """,
        ("2009-12-31", 1.6, 1.3),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
