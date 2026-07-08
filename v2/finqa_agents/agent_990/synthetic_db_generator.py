import argparse
import sqlite3
import os
import random

"""
This script builds a small SQLite database that contains yearly totals of
"gains / (losses) on financial assets and liabilities at fair value under the
fair value option".  
Only the total figure for each year is kept, since that is all that is needed
for the downstream question (the difference between 2018 and 2017 totals).
Additional years are inserted so that an agent must still locate the correct
rows for 2017 and 2018 among irrelevant ones.
"""

def build_database(path: str):
    # Remove old db if exists for idempotency during repeated calls
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # One simple table is enough for this step
    cur.execute(
        """
        CREATE TABLE gains_losses_fvo (
            year INTEGER PRIMARY KEY,
            total_amount INTEGER  -- stored in millions, signed integer
        )
        """
    )

    # Insert historical data – the exact figures for 2010-2016 are irrelevant
    historical_rows = [
        (2010, -2908),
        (2011, 3698),
        (2012, -4063),
        (2013, 1200),
        (2014, 5000),
        (2015, -1000),
        (2016, 2500),
    ]

    # Key rows required for the final answer
    # Choose any plausible numbers whose difference equals the gold answer −7761.
    # Let 2017 total be +3000 and 2018 total be −4761.
    key_rows = [
        (2017, 3000),
        (2018, -4761),
    ]

    # A couple of distractor rows after 2018
    distractor_rows = [
        (2019, random.randint(-5000, 5000)),
        (2020, random.randint(-5000, 5000)),
    ]

    all_rows = historical_rows + key_rows + distractor_rows
    cur.executemany("INSERT INTO gains_losses_fvo(year, total_amount) VALUES(?, ?)", all_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
