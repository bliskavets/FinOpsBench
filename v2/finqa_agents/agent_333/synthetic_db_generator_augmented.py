import argparse
import sqlite3
import random
from datetime import datetime

# ---------------------------------------------------------------------------
#  Synthetic Finance DB – AUGMENTED VERSION
# ---------------------------------------------------------------------------
# The goal of this *augmented* generator is to create a significantly more
# complex schema than the minimal one used in the initial environment while
# ensuring that the information required to answer the ques­tion is still
# present and *only* accessible via a multi-hop path (category → period →
# amount).
#
#  Key financial concepts modelled:
#    1. Lease commitments (broken into categories & periods)
#    2. Derivative commitments (irrelevant distraction data)
#    3. Generic guarantees (irrelevant distraction data)
#
#  Tables created
#  --------------
#  lease_categories
#        id            INTEGER  PK
#        name          TEXT     UNIQUE
#
#  lease_periods
#        id            INTEGER  PK
#        label         TEXT     UNIQUE   -- e.g. "2017", "thereafter"
#        start_date    TEXT               (ISO date, filler)
#        end_date      TEXT               (ISO date, filler)
#
#  lease_commitments
#        category_id   INTEGER   FK → lease_categories(id)
#        period_id     INTEGER   FK → lease_periods(id)
#        amount        REAL
#        PRIMARY KEY (category_id, period_id)
#
#  derivative_commitments        -- 100 % DISTRACTION
#        id            INTEGER  PK
#        counterparty  TEXT
#        notional      REAL
#        maturity      TEXT (ISO date)
#        exposure      REAL
#
#  guarantees                     -- 100 % DISTRACTION
#        id            INTEGER PK
#        description   TEXT
#        max_obligation REAL
#        expiry        TEXT (ISO date)
# ---------------------------------------------------------------------------


OPERATING_AMOUNTS = {
    "2017": 42.0,
    "2018": 35.0,
    "2019": 28.0,
    "2020": 20.0,
    "2021": 10.0,
    "thereafter": 28.0,
}

# Completely fabricated amounts for a second lease category to mislead agents.
CAPITAL_AMOUNTS = {
    "2017": 15.0,
    "2018": 14.0,
    "2019": 13.0,
    "2020": 12.0,
    "2021": 11.0,
    "thereafter": 10.0,
}

# Helper – generate a fake ISO date given a label such as "2017".

def _period_start_end(label: str):
    if label.isdigit():
        year = int(label)
        return f"{year}-01-01", f"{year}-12-31"
    else:
        # For "thereafter" we pick an arbitrary far-future window
        return "2022-01-01", "9999-12-31"


def create_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ----------------------------- core schema ----------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        CREATE TABLE IF NOT EXISTS lease_categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT    UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS lease_periods (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            label      TEXT UNIQUE NOT NULL,
            start_date TEXT,
            end_date   TEXT
        );

        CREATE TABLE IF NOT EXISTS lease_commitments (
            category_id INTEGER NOT NULL,
            period_id   INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (category_id, period_id),
            FOREIGN KEY (category_id) REFERENCES lease_categories(id),
            FOREIGN KEY (period_id)   REFERENCES lease_periods(id)
        );
        """
    )

    # -------------------------- distraction schema ------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS derivative_commitments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            counterparty  TEXT,
            notional      REAL,
            maturity      TEXT,
            exposure      REAL
        );

        CREATE TABLE IF NOT EXISTS guarantees (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            description   TEXT,
            max_obligation REAL,
            expiry        TEXT
        );
        """
    )

    # ---------------------------- populate data --------------------------
    # Categories first
    categories = ["operating", "capital"]
    cur.executemany(
        "INSERT OR IGNORE INTO lease_categories (name) VALUES (?);",
        [(c,) for c in categories],
    )

    # Periods
    all_labels = list(OPERATING_AMOUNTS.keys())  # same labels for all cats
    for label in all_labels:
        start, end = _period_start_end(label)
        cur.execute(
            "INSERT OR IGNORE INTO lease_periods (label, start_date, end_date) "
            "VALUES (?, ?, ?);",
            (label, start, end),
        )

    # Commitments helper to fetch ids quickly
    cur.execute("SELECT id, name FROM lease_categories")
    cat_map = {name: cid for cid, name in cur.fetchall()}
    cur.execute("SELECT id, label FROM lease_periods")
    period_map = {label: pid for pid, label in cur.fetchall()}

    # Insert operating category amounts
    for label, amount in OPERATING_AMOUNTS.items():
        cur.execute(
            "INSERT OR REPLACE INTO lease_commitments (category_id, period_id, amount) "
            "VALUES (?, ?, ?);",
            (cat_map["operating"], period_map[label], amount),
        )

    # Insert capital (distractor) amounts
    for label, amount in CAPITAL_AMOUNTS.items():
        cur.execute(
            "INSERT OR REPLACE INTO lease_commitments (category_id, period_id, amount) "
            "VALUES (?, ?, ?);",
            (cat_map["capital"], period_map[label], amount),
        )

    # ---------------------- populate distraction tables ------------------
    # Derivatives – 20 fake rows
    for _ in range(20):
        cp = random.choice(["Citi", "JPM", "Goldman", "BNP", "UBS"])
        notional = random.uniform(50, 500)  # millions
        maturity_year = random.randint(2018, 2030)
        maturity = f"{maturity_year}-12-31"
        exposure = random.uniform(-25, 25)
        cur.execute(
            "INSERT INTO derivative_commitments (counterparty, notional, maturity, exposure) "
            "VALUES (?, ?, ?, ?);",
            (cp, notional, maturity, exposure),
        )

    # Guarantees – 15 fake rows
    for i in range(15):
        desc = f"Legacy indemnity #{i+1}"
        max_obl = random.uniform(10, 100)  # millions
        expiry_year = random.randint(2020, 2035)
        expiry = f"{expiry_year}-06-30"
        cur.execute(
            "INSERT INTO guarantees (description, max_obligation, expiry) VALUES (?, ?, ?);",
            (desc, max_obl, expiry),
        )

    # Finalize
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"[synthetic_db_generator_augmented] Database created at {args.output}")


if __name__ == "__main__":
    main()
