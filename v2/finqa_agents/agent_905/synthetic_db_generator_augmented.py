import argparse
import sqlite3

"""
synthetic_db_generator_augmented.py

An augmented version of the synthetic database builder.  The schema is now
more granular and contains distractor information so that answering the target
question (the 2016 operating-lease payment as a percentage of the total future
operating-lease payments) requires navigating multiple hops while ignoring
irrelevant data.

Schema
------
1. years
   id            INTEGER PRIMARY KEY
   label         TEXT UNIQUE                -- e.g. "2016", "thereafter"

2. lease_categories
   id            INTEGER PRIMARY KEY
   name          TEXT UNIQUE                -- e.g. "operating", "finance"

3. operating_lease_payments
   id            INTEGER PRIMARY KEY
   year_id       INTEGER REFERENCES years(id)
   payment       INTEGER                    -- amount (in thousands)

4. finance_lease_payments   (distractor)
   id            INTEGER PRIMARY KEY
   year_id       INTEGER REFERENCES years(id)
   payment       INTEGER

5. lease_totals
   category_id   INTEGER REFERENCES lease_categories(id)
   amount        INTEGER                    -- total minimum future payments

6. notes_receivable   (completely irrelevant distraction)
   id            INTEGER PRIMARY KEY
   counterparty  TEXT
   principal     INTEGER
   rate          REAL

The data for the *operating* category matches the scenario exactly, while a
variety of plausible but irrelevant rows are inserted elsewhere.
"""

# ---------------------------------------------------------------------------
# Constants – the ground-truth numbers for the *operating* lease category.
# ---------------------------------------------------------------------------
OPERATING_SCHEDULE = {
    "2016": 6306,
    "2017": 6678,
    "2018": 6260,
    "2019": 5809,
    "2020": 5580,
    "thereafter": 21450,
}
OPERATING_TOTAL = 52083  # in thousands

# Dummy numbers for a distracting "finance" lease category.  These are made up
# and *not* required to answer the question.
FINANCE_SCHEDULE = {
    "2016": 11200,
    "2017": 10950,
    "2018": 10300,
    "2019": 9800,
    "thereafter": 40500,
}
FINANCE_TOTAL = sum(FINANCE_SCHEDULE.values())


# ---------------------------------------------------------------------------
# Database construction helpers
# ---------------------------------------------------------------------------

def _drop_tables(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS finance_lease_payments;
        DROP TABLE IF EXISTS operating_lease_payments;
        DROP TABLE IF EXISTS lease_totals;
        DROP TABLE IF EXISTS lease_categories;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS notes_receivable;
        """
    )


def _create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE years (
            id     INTEGER PRIMARY KEY,
            label  TEXT UNIQUE
        );

        CREATE TABLE lease_categories (
            id    INTEGER PRIMARY KEY,
            name  TEXT UNIQUE
        );

        CREATE TABLE operating_lease_payments (
            id       INTEGER PRIMARY KEY,
            year_id  INTEGER REFERENCES years(id),
            payment  INTEGER
        );

        CREATE TABLE finance_lease_payments (
            id       INTEGER PRIMARY KEY,
            year_id  INTEGER REFERENCES years(id),
            payment  INTEGER
        );

        CREATE TABLE lease_totals (
            category_id INTEGER REFERENCES lease_categories(id),
            amount      INTEGER
        );

        CREATE TABLE notes_receivable (
            id           INTEGER PRIMARY KEY,
            counterparty TEXT,
            principal    INTEGER,
            rate         REAL
        );
        """
    )


def _insert_static_data(cur):
    # -------------------------------------------------------------------
    # 1. years table – include all years referenced plus a few extras.
    # -------------------------------------------------------------------
    all_year_labels = set(OPERATING_SCHEDULE.keys()) | set(FINANCE_SCHEDULE.keys())
    # add some irrelevant years
    all_year_labels.update({"2013", "2014", "2015", "2021"})

    for y in sorted(all_year_labels):
        cur.execute("INSERT INTO years(label) VALUES (?)", (y,))

    # -------------------------------------------------------------------
    # 2. lease categories
    # -------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO lease_categories(name) VALUES (?)",
        [("operating",), ("finance",), ("capital",)],  # capital is extra noise
    )

    # Helper to fetch IDs we just created
    def get_year_id(label):
        row = cur.execute("SELECT id FROM years WHERE label = ?", (label,)).fetchone()
        return row[0]

    def get_cat_id(name):
        row = cur.execute("SELECT id FROM lease_categories WHERE name = ?", (name,)).fetchone()
        return row[0]

    # -------------------------------------------------------------------
    # 3. operating lease payments
    # -------------------------------------------------------------------
    for year, amt in OPERATING_SCHEDULE.items():
        cur.execute(
            "INSERT INTO operating_lease_payments(year_id, payment) VALUES (?, ?)",
            (get_year_id(year), amt),
        )

    # -------------------------------------------------------------------
    # 4. finance lease payments (distractor)
    # -------------------------------------------------------------------
    for year, amt in FINANCE_SCHEDULE.items():
        cur.execute(
            "INSERT INTO finance_lease_payments(year_id, payment) VALUES (?, ?)",
            (get_year_id(year), amt),
        )

    # -------------------------------------------------------------------
    # 5. lease_totals table
    # -------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO lease_totals(category_id, amount) VALUES (?, ?)",
        [
            (get_cat_id("operating"), OPERATING_TOTAL),
            (get_cat_id("finance"), FINANCE_TOTAL),
            (get_cat_id("capital"), 88000),  # bogus number
        ],
    )

    # -------------------------------------------------------------------
    # 6. notes_receivable – purely irrelevant distraction
    # -------------------------------------------------------------------
    notes = [
        ("Acme Corp", 3000, 8.0),
        ("Globex Inc", 1500, 6.5),
    ]
    cur.executemany(
        "INSERT INTO notes_receivable(counterparty, principal, rate) VALUES (?,?,?)",
        notes,
    )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _drop_tables(cur)
    _create_schema(cur)
    _insert_static_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
