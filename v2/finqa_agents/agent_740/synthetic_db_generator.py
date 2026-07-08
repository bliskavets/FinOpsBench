import argparse
import sqlite3

# Data extracted from the scenario (all numbers already converted to thousands)
OPERATING_INCOME_2016 = [
    ("north america", 2016, 408424),
    ("emea", 2016, 11420),
    ("asia-pacific", 2016, 68338),
    ("latin america", 2016, -33891),
    ("connected fitness", 2016, -36820),
    ("total", 2016, 417471),  # aggregate row
]

def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop the table if it exists so that reruns overwrite cleanly
    cur.execute("DROP TABLE IF EXISTS operating_income_by_segment")

    # Create schema
    cur.execute(
        """
        CREATE TABLE operating_income_by_segment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            operating_income_thousands REAL NOT NULL
        )
        """
    )

    # Populate with 2016 data only (minimal set to answer the question)
    cur.executemany(
        "INSERT INTO operating_income_by_segment (segment, year, operating_income_thousands) VALUES (?,?,?)",
        OPERATING_INCOME_2016,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created")
    args = parser.parse_args()

    build_database(args.output)

if __name__ == "__main__":
    main()
