import argparse
import sqlite3

# Synthetic database generator for the finance scenario
# Creates only the data that are strictly needed to answer the question
# "What percentage of total consolidated revenues was gfs segment in 2017?"

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (idempotency when the generator is re-run)
    cur.execute("DROP TABLE IF EXISTS segment_revenues")

    # Simple schema: each row represents the revenue (in millions) for a segment in a specific year
    cur.execute(
        """
        CREATE TABLE segment_revenues (
            segment TEXT NOT NULL,
            year INTEGER NOT NULL,
            revenue_mn REAL NOT NULL,
            PRIMARY KEY (segment, year)
        )
        """
    )

    # Insert only the rows that are required to compute the answer
    data = [
        ("ifs", 2017, 4630),
        ("gfs", 2017, 4138),
        ("corporate_and_other", 2017, 355),
        ("total_consolidated_revenues", 2017, 9123),
        # keeping the other years for completeness (not strictly required, but harmless)
        ("ifs", 2016, 4525),
        ("gfs", 2016, 4250),
        ("corporate_and_other", 2016, 466),
        ("total_consolidated_revenues", 2016, 9241),
        ("ifs", 2015, 3809),
        ("gfs", 2015, 2361),
        ("corporate_and_other", 2015, 426),
        ("total_consolidated_revenues", 2015, 6596),
    ]

    cur.executemany("INSERT INTO segment_revenues VALUES (?, ?, ?)", data)
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()