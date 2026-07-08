import argparse
import sqlite3

"""
This script builds the **minimal** SQLite database that is required to compute the
answer for the question:
    "In 2011 what was the percent of residential mortgages to the total
     liabilities at December 31?"

Only the data that is strictly necessary to answer the question are inserted so
that the later "tools.py" abstraction layer can expose a concise, purposeful API.

Schema
------
liability_details
    id                INTEGER PRIMARY KEY AUTOINCREMENT
    year              INTEGER            -- calendar year
    date_label        TEXT               -- e.g. "january 1", "december 31"
    category          TEXT               -- "residential mortgages", "home equity", "total"
    amount_millions   REAL               -- numeric amount expressed in millions

For our task we only need the rows corresponding to the year 2011 and the
"december 31" snapshot.  The generator, however, also inserts a couple of extra
rows from the same table just to make the schema look lifelike (they are *not*
needed for the final computation).
"""

DECEMBER_31_DATA_2011 = [
    (2011, "december 31", "residential mortgages", 83.0),
    (2011, "december 31", "home equity",            47.0),
    (2011, "december 31", "total",                  130.0),
]

# A few non-essential rows – they are irrelevant for answering the question but
# make the DB look more realistic.
EXTRA_ROWS = [
    (2011, "january 1", "residential mortgages", 144.0),
    (2011, "january 1", "home equity",            150.0),
    (2011, "january 1", "total",                  294.0),

    (2010, "december 31", "residential mortgages", 144.0),
    (2010, "december 31", "home equity",           150.0),
    (2010, "december 31", "total",                 294.0),
]


def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency for repeated runs).
    cur.execute("DROP TABLE IF EXISTS liability_details")

    cur.execute(
        """
        CREATE TABLE liability_details (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            date_label      TEXT    NOT NULL,
            category        TEXT    NOT NULL,
            amount_millions REAL    NOT NULL
        )
        """
    )

    all_rows = DECEMBER_31_DATA_2011 + EXTRA_ROWS
    cur.executemany(
        "INSERT INTO liability_details (year, date_label, category, amount_millions) VALUES (?, ?, ?, ?)",
        all_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the generated SQLite database should be stored",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
