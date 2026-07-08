import argparse
import sqlite3
from datetime import datetime

"""
This generator builds a **minimal** sqlite database that contains exactly the
pieces of structured data necessary for the downstream tools / agent to answer
our task’s question:
    "What was the total reinsurance coverage secured in 2014 in thousands?"

For the purposes of the synthetic environment we model every *piece* of
reinsurance capacity that was secured through an agreement during the year in a
single table named `reinsurance_agreements`.

Schema:  reinsurance_agreements(
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            agreement_date     TEXT    -- ISO date string (YYYY-MM-DD)
            coverage_thousand  INTEGER -- amount of coverage in thousands
            description        TEXT    -- free-form description / peril type
        )

We populate the table with the two April-24-2014 agreements that together sum
up to 450 000 (250 000 + 200 000) and throw in a couple of totally irrelevant
rows that **do not belong to 2014** just to make the environment slightly less
trivial while leaving the correct answer intact.
"""

def build_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop if exists for idempotency when re-running.
    cur.execute("DROP TABLE IF EXISTS reinsurance_agreements")

    cur.execute(
        """
        CREATE TABLE reinsurance_agreements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agreement_date TEXT NOT NULL,
            coverage_thousand INTEGER NOT NULL,
            description TEXT
        )
        """
    )

    # ----- Insert the rows that are ACTUALLY relevant to the answer. -----
    data_2014 = [
        ("2014-04-24", 250_000, "Named storm coverage – southeastern U.S."),
        ("2014-04-24", 200_000, "Named storm & earthquake coverage – multi-region"),
    ]

    cur.executemany(
        "INSERT INTO reinsurance_agreements (agreement_date, coverage_thousand, description) VALUES (?,?,?)",
        data_2014,
    )

    # ----- A handful of decoy entries to increase environment complexity. -----
    decoys = [
        ("2013-05-15", 300_000, "Earthquake coverage – western U.S."),
        ("2015-07-30", 150_000, "Windstorm coverage – Gulf Coast"),
    ]
    cur.executemany(
        "INSERT INTO reinsurance_agreements (agreement_date, coverage_thousand, description) VALUES (?,?,?)",
        decoys,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite DB for the reinsurance-coverage scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite database will be saved")
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()