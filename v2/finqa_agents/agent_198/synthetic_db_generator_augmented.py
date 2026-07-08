import argparse
import os
import sqlite3
from datetime import datetime
from random import randint, choice, uniform

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more elaborate SQLite database than the minimal version.  The goal
is to keep the information required to answer the core question while adding
additional tables, relations and a significant amount of "noise" data that is
plausible in a finance-oriented environment.  This additional complexity is
intended to make agent reasoning more challenging (extra hops, misleading
paths, etc.) without preventing retrieval of the correct answer.

Schema overview (all primary keys are INTEGER autoincrement):

1. categories
   * id – integer PK
   * name – text, e.g. "Derivative Receivables"

2. metrics
   * id – integer PK
   * name – text, e.g. "total net of cash collateral"
   * category_id – FK → categories(id)

3. years
   * id – integer PK
   * year – integer (four-digit year)
   * notes – free-text (occasionally filled)

4. metric_amounts
   * id – integer PK
   * metric_id – FK → metrics(id)
   * year_id  – FK → years(id)
   * amount_mn – integer amount in millions of USD

5. quarterly_breakdown  (irrelevant noise for current task)
   * id – integer PK
   * metric_id – FK → metrics(id)
   * fiscal_year – integer
   * quarter – integer (1–4)
   * amount_mn – integer

Only the combination of tables 1–4 is required to obtain the needed figures
(through a couple of joins).  Table 5 is pure distraction.
"""

DERIVATIVE_METRICS = [
    "total net of cash collateral",
    "liquid securities and other cash collateral held against derivative receivables",
    "total net of all collateral",
    # extra noise metrics
    "credit valuation adjustment",
    "debit valuation adjustment",
    "peak exposure value",
]

LIQUIDITY_METRICS = [
    "average daily liquidity reserve",
    "high-quality liquid assets (HQLA)",
    "liquidity coverage ratio (LCR)",
]

# Core numerical facts needed for the task
CORE_VALUES = {
    ("total net of cash collateral", 2018): 54213,
    ("total net of cash collateral", 2017): 56523,
}


def create_connection(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def build_schema(cur: sqlite3.Cursor):
    # Drop everything if re-running to ensure idempotence
    cur.executescript(
        """
        DROP TABLE IF EXISTS quarterly_breakdown;
        DROP TABLE IF EXISTS metric_amounts;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS categories;
        """
    )

    cur.executescript(
        """
        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );

        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER NOT NULL UNIQUE,
            notes TEXT
        );

        CREATE TABLE metric_amounts (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            amount_mn  INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id),
            FOREIGN KEY (year_id)   REFERENCES years(id)
        );

        CREATE TABLE quarterly_breakdown (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id   INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            quarter     INTEGER NOT NULL,
            amount_mn   INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )


def seed_reference_data(cur: sqlite3.Cursor):
    # Insert categories
    cur.executemany(
        "INSERT INTO categories (name) VALUES (?)",
        [("Derivative Receivables",), ("Liquidity & Funding",)],
    )

    # Map category names to IDs
    cur.execute("SELECT id, name FROM categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # Insert metrics
    for m in DERIVATIVE_METRICS:
        cur.execute(
            "INSERT INTO metrics (name, category_id) VALUES (?, ?)",
            (m, cat_id_map["Derivative Receivables"]),
        )
    for m in LIQUIDITY_METRICS:
        cur.execute(
            "INSERT INTO metrics (name, category_id) VALUES (?, ?)",
            (m, cat_id_map["Liquidity & Funding"]),
        )

    # Insert years 2016-2020 to create additional noise
    for y in range(2016, 2021):
        note = None
        if y == 2020:
            note = "COVID-19 pandemic affected markets."  # arbitrary note
        cur.execute("INSERT INTO years (year, notes) VALUES (?, ?)", (y, note))


def seed_metric_amounts(cur: sqlite3.Cursor):
    # Helper to fetch IDs quickly
    cur.execute("SELECT id, name FROM metrics")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    cur.execute("SELECT id, year FROM years")
    year_id_map = {year: yid for yid, year in cur.fetchall()}

    # 1. Insert the core values required for the task
    for (metric_name, year), amount in CORE_VALUES.items():
        cur.execute(
            "INSERT INTO metric_amounts (metric_id, year_id, amount_mn) VALUES (?, ?, ?)",
            (metric_id_map[metric_name], year_id_map[year], amount),
        )

    # 2. Insert synthetic / noisy values for other metrics and years
    for metric in metric_id_map.keys():
        for year in year_id_map.keys():
            if (metric, year) in CORE_VALUES:  # already inserted above
                continue
            # Generate a plausible but meaningless random number between 10k and 80k
            random_amount = randint(10000, 80000)
            cur.execute(
                "INSERT INTO metric_amounts (metric_id, year_id, amount_mn) VALUES (?, ?, ?)",
                (metric_id_map[metric], year_id_map[year], random_amount),
            )

    # 3. Populate quarterly_breakdown for noise metrics
    cur.execute("SELECT id FROM metrics")
    metric_ids = [row[0] for row in cur.fetchall()]
    for metric_id in metric_ids:
        for fy in range(2016, 2021):
            # Produce Q1-Q4 amounts summing roughly to the annual amount +/- 10%
            annual_amount = randint(40000, 90000)
            quarters = [annual_amount * uniform(0.20, 0.30) for _ in range(4)]
            for q, amt in enumerate(quarters, start=1):
                cur.execute(
                    "INSERT INTO quarterly_breakdown (metric_id, fiscal_year, quarter, amount_mn) VALUES (?, ?, ?, ?)",
                    (metric_id, fy, q, int(amt)),
                )


def generate_db(db_path: str):
    conn = create_connection(db_path)
    cur = conn.cursor()

    build_schema(cur)
    seed_reference_data(cur)
    seed_metric_amounts(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB for the agent environment.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_db(args.output)
    print(f"Augmented synthetic database created at {args.output} – {datetime.now().isoformat(timespec='seconds')}")