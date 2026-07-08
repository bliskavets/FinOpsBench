import argparse
import sqlite3
import os

"""
This script creates a very small SQLite database that contains only the
information that is required to answer the question:

    "What was operating income return on sales on the discontinued glass
     segment in 2017?"

Operating income return on sales (ROS) = Income from operations / Net sales.
Thus, we only need the discontinued-glass-segment net sales and income from
operations for the years 2016-2018 (2017 is the target but we store all three
rows exactly as the original table shows).

Table created
-------------
GlassSegmentFinancials
    year                     INTEGER PRIMARY KEY
    net_sales_millions       REAL   -- Net sales, $ in millions
    income_from_ops_millions REAL   -- Income from operations, $ in millions

Running the script
------------------
python synthetic_db_generator.py --output synthetic_finance.db

The resulting file `synthetic_finance.db` will sit in the working directory and
can be queried by the higher-level tool wrappers that will be provided in
`tools.py`.
"""

def build_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or "./", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists (idempotency)
    cur.execute("DROP TABLE IF EXISTS GlassSegmentFinancials;")

    # Create the table
    cur.execute(
        """
        CREATE TABLE GlassSegmentFinancials (
            year INTEGER PRIMARY KEY,
            net_sales_millions REAL NOT NULL,
            income_from_ops_millions REAL NOT NULL
        );
        """
    )

    # Insert rows – values taken from the scenario's table (amounts are in millions)
    financial_rows = [
        (2018, 2014, 21),
        (2017, 217, 30),
        (2016, 908, 111),
    ]
    cur.executemany(
        "INSERT INTO GlassSegmentFinancials (year, net_sales_millions, income_from_ops_millions) VALUES (?, ?, ?);",
        financial_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()