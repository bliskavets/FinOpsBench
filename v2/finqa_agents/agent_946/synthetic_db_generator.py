import argparse
import sqlite3

"""
This script creates a very small synthetic sqlite database that is *just* sufficient
for answering the question in the scenario:
    "what was the percentage cumulative total return for apple inc . for the five year period ended september 2018?"

We model two simple tables:
1. companies(id INTEGER PRIMARY KEY, name TEXT UNIQUE)
2. performance(id INTEGER PRIMARY KEY, company_id INTEGER, date_label TEXT, cumulative_value REAL)

For the present task we populate the database with the values that matter for the
calculation: the cumulative-total-return index level (base 100 in September 2013)
for Apple Inc. and three reference indices at two snapshots – September-2013 and
September-2018.  This is enough to allow tools (to be written later) to retrieve
Apple’s starting and ending values and compute the percentage growth over the
five-year horizon.

NOTE: The script purposefully inserts the *numeric* values only; any formatting
("$" signs, commas, etc.) will be added later by tools or higher-level code if
needed.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS performance")
    cur.execute("DROP TABLE IF EXISTS companies")

    cur.execute(
        """CREATE TABLE companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                date_label TEXT NOT NULL,              -- e.g. 'september2013'
                cumulative_value REAL NOT NULL,        -- value of $100 investment on that date
                FOREIGN KEY(company_id) REFERENCES companies(id)
            )"""
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert companies / indices that show up in the scenario
    companies = [
        "apple inc .",
        "s&p 500 index",
        "s&p information technology index",
        "dow jones u.s . technology supersector index",
    ]
    company_ids = {}
    for name in companies:
        cur.execute("INSERT INTO companies(name) VALUES (?)", (name,))
        company_ids[name] = cur.lastrowid

    # Helper to add a performance snapshot
    def add_perf(name: str, date_label: str, value: float):
        cur.execute(
            "INSERT INTO performance(company_id, date_label, cumulative_value) VALUES (?,?,?)",
            (company_ids[name], date_label, value),
        )

    # Data points exactly as in the table from the scenario.
    # Only September 2013 (baseline) and September 2018 (five-year end) are needed
    # to compute the requested cumulative return.
    data_points = {
        "apple inc .": {"september2013": 100, "september2018": 359},
        "s&p 500 index": {"september2013": 100, "september2018": 192},
        "s&p information technology index": {"september2013": 100, "september2018": 275},
        "dow jones u.s . technology supersector index": {"september2013": 100, "september2018": 266},
    }

    for comp, points in data_points.items():
        for date_lbl, val in points.items():
            add_perf(comp, date_lbl, val)

    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic SQLite DB for the financial scenario."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where DB will be saved"
    )

    args = parser.parse_args()
    main(args.output)
