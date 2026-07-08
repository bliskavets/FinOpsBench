import argparse
import sqlite3

# Data corresponding to the contractual-obligations table taken from the scenario
CONTRACTUAL_OBLIGATIONS = [
    # category, total, <1y, 1-2y, 3-5y, >5y
    ("long-term debt", 323.6, 7.2, 7.2, 202.9, 106.3),
    ("fixed rate interest", 38.6, 4.6, 8.1, 7.2, 18.7),
    ("operating leases", 37.4, 19.5, 7.9, 4.2, 5.8),
    ("purchase obligations", 150.8, 141.4, 5.8, 3.6, 2014.0),  # notice big >5y amount
    ("pension and post-retirement obligations", 66.0, 0.9, 9.5, 8.6, 47.0),
    ("total", 616.4, 173.6, 38.5, 226.5, 177.8),
]

def build_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Recreate the table each time for idempotency
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")
    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE,
            total REAL,
            less_than_1_year REAL,
            years_1_2 REAL,
            years_3_5 REAL,
            more_than_5_years REAL
        )
        """
    )

    cur.executemany(
        """INSERT INTO contractual_obligations
               (category, total, less_than_1_year, years_1_2, years_3_5, more_than_5_years)
               VALUES (?, ?, ?, ?, ?, ?)""",
        CONTRACTUAL_OBLIGATIONS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination sqlite file")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
