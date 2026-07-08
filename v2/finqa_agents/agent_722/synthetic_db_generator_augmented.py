import argparse
import os
import sqlite3
import random


"""synthetic_db_generator_augmented.py
------------------------------------------------
This module builds an "augmented" version of the synthetic SQLite database.  
The schema purposefully introduces additional indirection, extra tables and
rows that are *not* necessary to solve the target task, thereby making the
execution environment noisier and multi-hop in nature.

Key design choices to add complexity while keeping the required signal intact:
1.   A dedicated `years` dimension table is introduced so that the desired
     balance values must be looked-up through a foreign-key join rather than
     a single table.
2.   A generic `financial_metrics` catalogue is created.  The metric needed
     for the task –  `gross_liability_unrecognized_tax_benefits_balance_eoy`
     – is only one of many rows.  Decoys are inserted to mislead naïve
     strategies.
3.   The core numeric facts are stored in `yearly_financial_values`, which
     references *both* the `years` and `financial_metrics` tables.
4.   Values are recorded in *thousands* of USD.  A separate `unit_conversions`
     table expresses how to convert any stored unit to *millions* of USD.
     Consequently, the agent has to perform a unit conversion step.
5.   Extra, irrelevant data points (additional years & metrics) are generated
     to further clutter the search space.

Despite the added complexity, the crucial pieces of information – the balances
for 2015 (74.6 million USD) and 2016 (75.9 million USD) – are preserved and
reachable through the above schema.
"""

# ---------------------------------------------------------------------------
# Data to embed (the factual numbers required to answer the benchmark task)
# ---------------------------------------------------------------------------
TARGET_BALANCES_MILLIONS = {
    2015: 74.6,
    2016: 75.9,
    2017: 61.5,
}

# Random decoy years before/after the target period
DECOY_YEARS = [2012, 2013, 2014, 2018, 2019]

# Decoy metrics (the real one we need is also included later)
DECOY_METRICS = [
    "net_income",
    "total_revenue",
    "operating_cash_flow",
    "research_and_development_expense",
    "goodwill_impairment_charge",
]

REAL_METRIC_NAME = "gross_liability_unrecognized_tax_benefits_balance_eoy"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    # Ensure idempotency for re-runs
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------
    # Schema creation
    # ---------------------
    cur.execute(
        """
        CREATE TABLE years (
            year_id   INTEGER PRIMARY KEY,
            calendar_year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_financial_values (
            value_id   INTEGER PRIMARY KEY,
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            amount     REAL NOT NULL,
            unit       TEXT NOT NULL,
            FOREIGN KEY(year_id)   REFERENCES years(year_id),
            FOREIGN KEY(metric_id) REFERENCES financial_metrics(metric_id)
        );
        """
    )

    # Optional conversion table so a tool (or agent) can resolve units -> millions
    cur.execute(
        """
        CREATE TABLE unit_conversions (
            unit TEXT PRIMARY KEY,
            multiplier_to_millions REAL NOT NULL
        );
        """
    )

    # ---------------------
    # Static lookup data
    # ---------------------
    unit_rows = [
        ("kUSD", 0.001),   # thousand USD to million USD
        ("MUSD", 1.0),     # already in million USD
    ]
    cur.executemany("INSERT INTO unit_conversions (unit, multiplier_to_millions) VALUES (?, ?);", unit_rows)

    # ---------------------
    # Populate `years`
    # ---------------------
    all_years = sorted(set(list(TARGET_BALANCES_MILLIONS.keys()) + DECOY_YEARS))
    cur.executemany(
        "INSERT INTO years (calendar_year) VALUES (?);",
        [(y,) for y in all_years],
    )

    # Build a mapping from calendar_year -> year_id for later FK insertions
    cur.execute("SELECT year_id, calendar_year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ---------------------
    # Populate `financial_metrics`
    # ---------------------
    all_metrics = DECOY_METRICS + [REAL_METRIC_NAME]
    cur.executemany(
        "INSERT INTO financial_metrics (metric_name) VALUES (?);",
        [(m,) for m in all_metrics],
    )
    cur.execute("SELECT metric_id, metric_name FROM financial_metrics;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ---------------------
    # Populate `yearly_financial_values`
    # ---------------------
    # 1. Insert the *real* metric values in thousands USD (kUSD)
    real_metric_id = metric_id_map[REAL_METRIC_NAME]
    real_rows = []
    for year, balance_million in TARGET_BALANCES_MILLIONS.items():
        year_id = year_id_map[year]
        amount_kusd = balance_million * 1000.0  # convert to thousands
        real_rows.append((year_id, real_metric_id, amount_kusd, "kUSD"))
    cur.executemany(
        """
        INSERT INTO yearly_financial_values (year_id, metric_id, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        real_rows,
    )

    # 2. Generate decoy values for the other metrics & years
    decoy_rows = []
    random.seed(42)  # reproducibility
    for year in all_years:
        for metric in DECOY_METRICS:
            year_id = year_id_map[year]
            metric_id = metric_id_map[metric]

            # fabricate some random number between 10 and 1000 (kUSD or MUSD)
            if random.random() < 0.5:
                unit = "kUSD"
                amount = random.uniform(10, 1000)
            else:
                unit = "MUSD"
                amount = random.uniform(10, 1000)
            decoy_rows.append((year_id, metric_id, amount, unit))
    cur.executemany(
        """
        INSERT INTO yearly_financial_values (year_id, metric_id, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        decoy_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database file to generate (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
