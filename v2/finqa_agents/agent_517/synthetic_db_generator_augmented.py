import argparse
import sqlite3
from random import randint, choice, seed

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a more elaborate SQLite database than the minimal version
produced in *synthetic_db_generator.py*.  The goal is to make the reasoning
path longer (and therefore harder for an agent) while **preserving** the
facts necessary to recover the correct answer.

Schema
======
    Companies
        id            INTEGER  PRIMARY KEY
        name          TEXT UNIQUE NOT NULL

    StatementMeta
        id            INTEGER  PRIMARY KEY
        company_id    INTEGER NOT NULL  REFERENCES Companies(id)
        statement_date TEXT      NOT NULL  -- ISO-8601, e.g. "2016-12-31"

    PaymentCategories
        id            INTEGER  PRIMARY KEY
        category_name TEXT UNIQUE NOT NULL -- e.g. "long_term_debt"

    Payments
        id            INTEGER  PRIMARY KEY
        company_id    INTEGER NOT NULL  REFERENCES Companies(id)
        year          INTEGER NOT NULL
        amount_k      INTEGER NOT NULL           -- already in thousands
        category_id   INTEGER NOT NULL  REFERENCES PaymentCategories(id)

The Payments table contains MANY rows that are **irrelevant** to the task:
  • amounts for other companies,
  • amounts for categories other than "long_term_debt",
  • years outside the 2017-2019 range.
These decoys are inserted on purpose to increase task complexity.
"""

# ---------------------------------------------------------------------------
# Hard-coded truth data (used in the final answer)
# ---------------------------------------------------------------------------
TRUTH_AMOUNTS = {
    2017: 307_403,
    2018: 828_084,
    2019: 724_899,
    2020: 795_000,
    2021: 1_674_548,
}

ENTERGY_COMPANY_NAME = "Entergy Consolidated"
STATEMENT_DATE = "2016-12-31"  # corresponds to Dec 31, 2016

# ---------------------------------------------------------------------------
# Synthetic noise generators -------------------------------------------------
# ---------------------------------------------------------------------------
OTHER_COMPANIES = [
    "SomeOtherCo",
    "Random Power LLC",
    "EnergyForU Inc.",
]

OTHER_CATEGORIES = [
    "lease_obligations",
    "doe_obligations",
    "short_term_notes",
]

seed(42)  # deterministic pseudo-randomness so CI runs are reproducible


def create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS Companies (
            id    INTEGER PRIMARY KEY,
            name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS StatementMeta (
            id              INTEGER PRIMARY KEY,
            company_id      INTEGER NOT NULL REFERENCES Companies(id),
            statement_date  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS PaymentCategories (
            id             INTEGER PRIMARY KEY,
            category_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Payments (
            id           INTEGER PRIMARY KEY,
            company_id   INTEGER NOT NULL REFERENCES Companies(id),
            year         INTEGER NOT NULL,
            amount_k     INTEGER NOT NULL,
            category_id  INTEGER NOT NULL REFERENCES PaymentCategories(id)
        );
        """
    )


def insert_companies(cur):
    # Main company
    cur.execute("INSERT OR IGNORE INTO Companies (name) VALUES (?);", (ENTERGY_COMPANY_NAME,))

    # Distractor companies
    for cname in OTHER_COMPANIES:
        cur.execute("INSERT OR IGNORE INTO Companies (name) VALUES (?);", (cname,))


def insert_categories(cur):
    # Truth category first
    cur.execute("INSERT OR IGNORE INTO PaymentCategories (category_name) VALUES ('long_term_debt');")

    # Noise categories
    for cat in OTHER_CATEGORIES:
        cur.execute(
            "INSERT OR IGNORE INTO PaymentCategories (category_name) VALUES (?);",
            (cat,),
        )


def insert_statement_meta(cur):
    # Associate the 2016 statement date to the Entergy company
    cur.execute("SELECT id FROM Companies WHERE name = ?;", (ENTERGY_COMPANY_NAME,))
    entergy_id = cur.fetchone()[0]

    cur.execute(
        "INSERT OR IGNORE INTO StatementMeta (company_id, statement_date) VALUES (?, ?);",
        (entergy_id, STATEMENT_DATE),
    )

    # Add spurious statement dates for other companies
    for cname in OTHER_COMPANIES:
        cur.execute("SELECT id FROM Companies WHERE name = ?;", (cname,))
        cid = cur.fetchone()[0]
        bogus_date = f"{randint(2010, 2015)}-12-31"
        cur.execute(
            "INSERT OR IGNORE INTO StatementMeta (company_id, statement_date) VALUES (?, ?);",
            (cid, bogus_date),
        )


def insert_truth_payments(cur):
    # Fetch ids first
    cur.execute("SELECT id FROM Companies WHERE name = ?;", (ENTERGY_COMPANY_NAME,))
    entergy_id = cur.fetchone()[0]
    cur.execute("SELECT id FROM PaymentCategories WHERE category_name = 'long_term_debt';")
    ltd_cat_id = cur.fetchone()[0]

    for yr, amt in TRUTH_AMOUNTS.items():
        cur.execute(
            """INSERT OR IGNORE INTO Payments
                   (company_id, year, amount_k, category_id)
                   VALUES (?, ?, ?, ?);""",
            (entergy_id, yr, amt, ltd_cat_id),
        )


def insert_noise_payments(cur):
    # Insert hundreds of irrelevant rows to distract the agent.
    #   – various companies
    #   – various categories
    #   – random years 2010-2025
    #   – random amounts
    cur.execute("SELECT id, name FROM Companies;")
    companies = cur.fetchall()

    cur.execute("SELECT id, category_name FROM PaymentCategories;")
    cats = cur.fetchall()

    for _ in range(300):
        comp_id, _ = choice(companies)
        cat_id, cat_name = choice(cats)
        # Avoid duplicating true rows for Entergy long-term debt
        if cat_name == "long_term_debt" and comp_id == companies[0][0]:
            continue
        yr = randint(2010, 2025)
        amt = randint(10_000, 2_000_000)  # in thousands
        cur.execute(
            "INSERT INTO Payments (company_id, year, amount_k, category_id) VALUES (?, ?, ?, ?);",
            (comp_id, yr, amt, cat_id),
        )


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_companies(cur)
    insert_categories(cur)
    insert_statement_meta(cur)
    insert_truth_payments(cur)
    insert_noise_payments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
