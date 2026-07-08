import argparse
import sqlite3

# Synthetic Database Generator for the re-insurance schedule scenario
# Creates a SQLite database with a single table that contains exactly the
# information required to answer the question "in 2008 what was the ratio of
# the direct amount to the amount ceded to other companies".

# We store monetary amounts as REAL (could also be INTEGER because they are all
# whole numbers, but REAL gives us flexibility if we ever add fractional data).

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS reinsurance_premiums (
    year INTEGER PRIMARY KEY,
    direct_amount REAL NOT NULL,
    ceded_to_other REAL NOT NULL,
    assumed_from_other REAL NOT NULL,
    net_amount REAL NOT NULL,
    percentage_assumed_to_net TEXT NOT NULL
);
"""

# Data extracted from the scenario description (amounts in millions of USD)
DATA_ROWS = [
    (2008, 16087.0, 6144.0, 3260.0, 13203.0, "25% ( 25 % )"),
    (2007, 14673.0, 5834.0, 3458.0, 12297.0, "28% ( 28 % )"),
    (2006, 13562.0, 5198.0, 3461.0, 11825.0, "29% ( 29 % )"),
]

INSERT_SQL = """
INSERT OR REPLACE INTO reinsurance_premiums
(year, direct_amount, ceded_to_other, assumed_from_other, net_amount, percentage_assumed_to_net)
VALUES (?, ?, ?, ?, ?, ?);
"""

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db with reinsurance premiums data")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Create table
    cur.execute(CREATE_TABLE_SQL)

    # Insert data rows
    cur.executemany(INSERT_SQL, DATA_ROWS)

    conn.commit()
    conn.close()

    print(f"Synthetic database generated at {args.output}")

if __name__ == "__main__":
    main()
