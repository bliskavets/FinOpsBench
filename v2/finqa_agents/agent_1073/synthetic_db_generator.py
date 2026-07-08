import argparse
import sqlite3

# Hard-coded data extracted from the scenario’s table.
# Values are expressed in millions of U.S. dollars, exactly as shown (no conversion)
DATA = [
    # year, intersegment_sales, total_sales
    (2015, 1687, 5142),
    (2014, 1941, 5450),
    (2013, 2235, 5561),
]

def create_db(path: str):
    """Create a SQLite database with a single table that stores sales figures
    required to compute the percentual reduction of intersegment sales
    relative to total sales between any two years."""
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # One table is enough for the basic environment
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS alumina_sales (
            year INTEGER PRIMARY KEY,
            intersegment_sales REAL NOT NULL,
            total_sales REAL NOT NULL
        );
        """
    )

    # Replace any existing content so the generator is idempotent
    cur.execute("DELETE FROM alumina_sales;")
    cur.executemany(
        "INSERT INTO alumina_sales (year, intersegment_sales, total_sales) VALUES (?,?,?);",
        DATA,
    )
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
