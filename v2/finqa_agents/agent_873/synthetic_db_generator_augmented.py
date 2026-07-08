import argparse
import sqlite3
import os
import random

"""
synthetic_db_generator_augmented.py

This *augmented* version of the database generator makes the path to the
solution longer by splitting the data across two related tables and by
introducing a considerable amount of additional (irrelevant) data that can
serve as distractors for an autonomous agent.

Schema (v2 – augmented):
------------------------------------------------------------
lease_expense_summary (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    lease_type      TEXT,        -- e.g. "operating lease", "finance lease"
    currency        TEXT         -- almost always "USD" but left generic on purpose
)

lease_expense_amounts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    summary_id      INTEGER,     -- FK → lease_expense_summary.id
    fiscal_year     INTEGER,
    amount_million  REAL,
    FOREIGN KEY(summary_id) REFERENCES lease_expense_summary(id)
)

In addition to the *operating lease* numbers that are required to answer the
question, we also insert synthetic data for two more categories and a larger
range of years so that the agent has to select the correct pathway.
"""

OPERATING_LEASE_AMOUNTS = {
    2010: 271,
    2011: 338,
    2012: 488,
    2013: 516,
    2014: 556,
    2015: 542,
}

# Completely fabricated figures for additional (distracting) lease categories
distractor_categories = {
    "finance lease": {
        2010: 95,
        2011: 110,
        2012: 120,
        2013: 140,
        2014: 160,
    },
    "short-term lease": {
        2011: 20,
        2012: 23,
        2013: 19,
        2014: 22,
    },
}


def create_database(db_path: str):
    # Ensure idempotency during repeated runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE lease_expense_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_type TEXT NOT NULL,
            currency TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_expense_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            summary_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY(summary_id) REFERENCES lease_expense_summary(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate tables – first the summaries, then the amounts
    # ------------------------------------------------------------------
    categories = ["operating lease"] + list(distractor_categories.keys())

    summary_rows = [(cat, "USD") for cat in categories]
    cur.executemany("INSERT INTO lease_expense_summary (lease_type, currency) VALUES (?, ?)", summary_rows)

    # Fetch the generated IDs so that we can reference them in lease_expense_amounts
    cur.execute("SELECT id, lease_type FROM lease_expense_summary")
    id_lookup = {row[1]: row[0] for row in cur.fetchall()}  # lease_type → id

    # Insert required operating-lease data
    for year, amount in OPERATING_LEASE_AMOUNTS.items():
        cur.execute(
            "INSERT INTO lease_expense_amounts (summary_id, fiscal_year, amount_million) VALUES (?, ?, ?)",
            (id_lookup["operating lease"], year, amount),
        )

    # Insert distractor data with a bit of random noise
    for cat, year_amounts in distractor_categories.items():
        for year, amount in year_amounts.items():
            # Add ±5% random noise to make patterns less obvious
            noise_factor = random.uniform(0.95, 1.05)
            noisy_amount = round(amount * noise_factor, 2)
            cur.execute(
                "INSERT INTO lease_expense_amounts (summary_id, fiscal_year, amount_million) VALUES (?, ?, ?)",
                (id_lookup[cat], year, noisy_amount),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()