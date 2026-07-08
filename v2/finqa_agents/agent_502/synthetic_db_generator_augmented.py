import argparse
import os
import sqlite3
from random import uniform, seed

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds an *augmented* SQLite database that stores the data needed
for the task **and** a considerable amount of distracting / auxiliary data in
order to make tool-based reasoning harder for an agent.

Schema overview
===============
1. categories               – master list of payment categories (id, name)
2. payments                 – annual *aggregated* figures per category
3. subsidiaries             – lookup table of fictitious subsidiaries
4. subsidiary_payments      – granular amounts per subsidiary & category
5. currency_rates           – FX rates (irrelevant but realistic noise)
6. notes_metadata           – completely unrelated descriptive blobs

The correct answer (absolute change between the 2019 and 2020 *deferred
acquisition payments*) can be obtained through different paths:
    • by reading the aggregated figures in `payments`, or
    • by summing the granular lines in `subsidiary_payments`.
Both pathways ultimately yield 65.7 (2019) and 20.0 (2020), resulting in
|65.7 − 20.0| = **45.7**.

A large amount of superfluous records are inserted intentionally so that an
agent that explores the DB naively will have to filter relevant information
through the provided tool abstractions.
"""

def build_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE payments (
            category_id INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (category_id, year),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        -- Below tables add depth / noise
        CREATE TABLE subsidiaries (
            subsidiary_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL
        );

        CREATE TABLE subsidiary_payments (
            subsidiary_id INTEGER NOT NULL,
            category_id   INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            amount        REAL    NOT NULL,
            FOREIGN KEY (subsidiary_id) REFERENCES subsidiaries(subsidiary_id),
            FOREIGN KEY (category_id)   REFERENCES categories(category_id)
        );

        CREATE TABLE currency_rates (
            year      INTEGER NOT NULL,
            currency  TEXT    NOT NULL,
            rate_to_usd REAL NOT NULL,
            PRIMARY KEY (year, currency)
        );

        CREATE TABLE notes_metadata (
            note_id INTEGER PRIMARY KEY AUTOINCREMENT,
            section TEXT,
            body    TEXT
        );
        """
    )


def insert_categories(cur: sqlite3.Cursor):
    categories = [
        "deferred acquisition payments",
        "redeemable noncontrolling interests",
        "total contingent acquisition payments",
        "integration costs",
        "misc obligations",
    ]
    cur.executemany("INSERT INTO categories(name) VALUES (?)", [(c,) for c in categories])


def insert_aggregated_payments(cur: sqlite3.Cursor):
    # Map category name → id
    cur.execute("SELECT category_id, name FROM categories")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    rows = []
    # true task-relevant figures
    deferred_amounts = {
        2019: 65.7,
        2020: 20.0,
        2021: 23.6,
        2022: 4.7,
        2023: 10.2,
        9999: 2.7,  # thereafter bucket
    }
    for yr, amt in deferred_amounts.items():
        rows.append((cat_map["deferred acquisition payments"], yr, amt))

    # Inject plenty of irrelevant data for other categories & years
    seed(42)
    for name in (
        "redeemable noncontrolling interests",
        "total contingent acquisition payments",
        "integration costs",
        "misc obligations",
    ):
        for yr in range(2017, 2024):
            # random but stable
            amt = round(uniform(5.0, 120.0), 1)
            rows.append((cat_map[name], yr, amt))

    cur.executemany("INSERT INTO payments(category_id, year, amount) VALUES (?,?,?)", rows)


def insert_subsidiaries(cur: sqlite3.Cursor):
    subs = [
        "Alpha Holdings Ltd.",
        "Beta Ventures LLC",
        "Gamma Industries Inc.",
        "Delta Partners GmbH",
    ]
    cur.executemany("INSERT INTO subsidiaries(name) VALUES (?)", [(s,) for s in subs])


def insert_subsidiary_payments(cur: sqlite3.Cursor):
    # get ids
    cur.execute("SELECT subsidiary_id, name FROM subsidiaries")
    subs = [row for row in cur.fetchall()]  # list of tuples (id, name)

    cur.execute("SELECT category_id FROM categories WHERE name = ?", ("deferred acquisition payments",))
    (deferred_cat_id,) = cur.fetchone()

    # Distribute the *true* deferred acquisition amounts across subsidiaries so
    # that their sum matches the aggregated figure inserted earlier.
    distribution_2019 = [25.2, 18.7, 12.3, 9.5]   # sums to 65.7
    distribution_2020 = [7.9, 3.6, 4.1, 4.4]      # sums to 20.0

    # Additional years (noise, sums still correct)
    distribution_2021 = [8.0, 6.2, 5.1, 4.3]      # sums to 23.6

    data = []
    for (sid, _), amount in zip(subs, distribution_2019):
        data.append((sid, deferred_cat_id, 2019, amount))
    for (sid, _), amount in zip(subs, distribution_2020):
        data.append((sid, deferred_cat_id, 2020, amount))
    for (sid, _), amount in zip(subs, distribution_2021):
        data.append((sid, deferred_cat_id, 2021, amount))

    # Inject *tons* of irrelevant subsidiary rows
    seed(123)
    for year in range(2018, 2024):
        for (sid, _) in subs:
            for cat_name in (
                "integration costs",
                "misc obligations",
            ):
                cur.execute("SELECT category_id FROM categories WHERE name = ?", (cat_name,))
                (cid,) = cur.fetchone()
                amt = round(uniform(1.0, 50.0), 2)
                data.append((sid, cid, year, amt))

    cur.executemany(
        "INSERT INTO subsidiary_payments(subsidiary_id, category_id, year, amount) VALUES (?,?,?,?)",
        data,
    )


def insert_currency_rates(cur: sqlite3.Cursor):
    seed(999)
    for year in range(2017, 2024):
        for ccy in ("EUR", "GBP", "BRL", "JPY"):
            rate = round(uniform(0.5, 1.5), 4)
            cur.execute(
                "INSERT INTO currency_rates(year, currency, rate_to_usd) VALUES (?,?,?)",
                (year, ccy, rate),
            )


def insert_notes_metadata(cur: sqlite3.Cursor):
    cur.execute(
        "INSERT INTO notes_metadata(section, body) VALUES (?, ?)",
        (
            "Legal matters",
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod...",
        ),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written",
    )
    args = parser.parse_args()

    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    build_schema(cur)
    insert_categories(cur)
    insert_aggregated_payments(cur)
    insert_subsidiaries(cur)
    insert_subsidiary_payments(cur)
    insert_currency_rates(cur)
    insert_notes_metadata(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
