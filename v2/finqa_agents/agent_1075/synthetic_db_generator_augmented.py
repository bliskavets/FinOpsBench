import argparse
import os
import random
import sqlite3
from pathlib import Path

# --------------------------
# Synthetic-data parameters
# --------------------------
COMPANY_NAMES = [
    "LKQ",                    # the *target* company for our question
    "AutoNation",
    "CarMax",
    "Penske Automotive",
]

RENTAL_CATEGORIES = [
    "warehouse",
    "equipment",
    "office",
]

# Hard-coded numbers that *matter* for the task (totals must sum to the
# narrative amounts 12.2 / 18.6 / 27.4 for LKQ).
LKQ_EXPENSES = {
    2005: [5.0, 4.0, 3.2],   # sums to 12.2
    2006: [8.0, 6.1, 4.5],   # sums to 18.6
    2007: [11.5, 9.2, 6.7],  # sums to 27.4
}

# For extra years / companies we generate innocuous random numbers that are
# *not* required to answer the question, but which increase DB size and
# potential distraction for an autonomous agent.
DISTRACTOR_YEARS = list(range(2003, 2013))


def _random_expense():
    """Return a pseudo-realistic random rental-expense figure (millions USD)."""
    return round(random.uniform(1.0, 35.0), 1)


def create_db(path: str):
    """Create a more elaborate SQLite database for the augmented environment."""
    # Ensure the directory exists and old DB (if any) is removed so that reruns
    # start from a clean slate.
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------
    # 1️⃣  Core schema
    # ------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        );

        CREATE TABLE rental_categories (
            category_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        );

        -- Granular rental-expense facts.  One row per company × year × category.
        CREATE TABLE rental_expenses (
            company_id     INTEGER NOT NULL REFERENCES companies(company_id),
            year           INTEGER NOT NULL,
            category_id    INTEGER NOT NULL REFERENCES rental_categories(category_id),
            amount_millions REAL   NOT NULL,
            PRIMARY KEY (company_id, year, category_id)
        );

        /* Additional tables that are *irrelevant* to the answer but add noise. */
        CREATE TABLE capital_expenditures (
            company_id  INTEGER,
            year        INTEGER,
            capex_millions REAL,
            PRIMARY KEY (company_id, year)
        );

        CREATE TABLE depreciation_expense (
            company_id INTEGER,
            year       INTEGER,
            amount_millions REAL,
            PRIMARY KEY (company_id, year)
        );
        """
    )

    # ------------------------------
    # 2️⃣  Populate dimension tables
    # ------------------------------
    cur.executemany("INSERT INTO companies (name) VALUES (?);", [(n,) for n in COMPANY_NAMES])
    cur.executemany("INSERT INTO rental_categories (name) VALUES (?);", [(c,) for c in RENTAL_CATEGORIES])

    # Helper look-ups
    cur.execute("SELECT company_id, name FROM companies;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}
    cur.execute("SELECT category_id, name FROM rental_categories;")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------
    # 3️⃣  Populate   rental_expenses
    # ------------------------------
    rows = []
    # 3a. LKQ – deterministic numbers that matter
    lkq_id = company_id_map["LKQ"]
    for yr, cat_values in LKQ_EXPENSES.items():
        for cat_name, value in zip(RENTAL_CATEGORIES, cat_values):
            rows.append((lkq_id, yr, cat_id_map[cat_name], value))

    # 3b. Distractor data for other companies / years
    for comp_name in COMPANY_NAMES:
        if comp_name == "LKQ":
            continue
        cid = company_id_map[comp_name]
        for yr in DISTRACTOR_YEARS:
            for cat in RENTAL_CATEGORIES:
                rows.append((cid, yr, cat_id_map[cat], _random_expense()))

    # Shuffle to avoid any unintentional ordering clues.
    random.shuffle(rows)
    cur.executemany(
        """
        INSERT INTO rental_expenses (company_id, year, category_id, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    # 3c. Populate the *irrelevant* fact tables
    capex_rows = []
    depr_rows = []
    for cid in company_id_map.values():
        for yr in DISTRACTOR_YEARS:
            capex_rows.append((cid, yr, round(random.uniform(10.0, 200.0), 1)))
            depr_rows.append((cid, yr, round(random.uniform(5.0, 50.0), 1)))

    cur.executemany(
        "INSERT INTO capital_expenditures (company_id, year, capex_millions) VALUES (?, ?, ?);",
        capex_rows,
    )
    cur.executemany(
        "INSERT INTO depreciation_expense (company_id, year, amount_millions) VALUES (?, ?, ?);",
        depr_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for the LKQ rental-expense scenario."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved."
    )
    args = parser.parse_args()

    random.seed(42)  # reproducibility for distractor data
    create_db(args.output)
