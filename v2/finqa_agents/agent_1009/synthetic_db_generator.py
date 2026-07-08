import argparse
import sqlite3
import os

# Synthetic database generator for the scenario
# --------------------------------------------------
# It produces an SQLite database that stores exactly the
# figures required to answer the question:
#   – AFS investment securities – average (per year)
#   – AFS investment securities – period-end (per year)
#
# For step-2 we keep the schema minimal: a single table which is
# sufficient to retrieve the two numbers for 2017.
# --------------------------------------------------

def build_database(db_path: str):
    # Remove an old db with the same name (if any) so that running the
    # generator twice always produces the same deterministic output.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Simple schema – one row per (year, metric)
    cur.execute(
        """
        CREATE TABLE afs_investment_securities (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,   -- 'average' or 'period_end'
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Insert the synthetic values taken from the table embedded in the
    # scenario description. We only populate what is strictly needed to
    # compute the ratio, but include multiple years so that later we can
    # expand the task if desired.
    data = [
        # year, metric, value (in millions)
        (2015, "average", 264758),
        (2015, "period_end", 238704),
        (2016, "average", 226892),
        (2016, "period_end", 236670),
        (2017, "average", 219345),
        (2017, "period_end", 200247),
    ]

    cur.executemany(
        "INSERT INTO afs_investment_securities (year, metric, value) VALUES (?,?,?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
