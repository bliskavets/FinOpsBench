import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the minimal version created
in step-2.  The goal is to lengthen the reasoning path for an agent by
spreading the relevant data across multiple tables and by adding realistic but
irrelevant noise tables.

Schema (overview)
=================
1. years
   • id INTEGER   PRIMARY KEY AUTOINCREMENT
   • calendar_year INTEGER UNIQUE NOT NULL

2. quarterly_catastrophe_losses
   • id       INTEGER PRIMARY KEY AUTOINCREMENT
   • year_id  INTEGER  NOT NULL  – FK → years(id)
   • quarter  INTEGER  NOT NULL  – (1-4)
   • loss_millions REAL NOT NULL – USD millions for the *quarter*

3. financial_kpi   (distractor)
   • id          INTEGER PRIMARY KEY AUTOINCREMENT
   • year_id     INTEGER NOT NULL – FK → years(id)
   • kpi_name    TEXT    NOT NULL (eg "combined_ratio")
   • kpi_value   REAL    NOT NULL

4. currency_rates (distractor)
   • id            INTEGER PRIMARY KEY AUTOINCREMENT
   • from_ccy      TEXT NOT NULL  (eg "USD")
   • to_ccy        TEXT NOT NULL  (eg "EUR")
   • rate          REAL NOT NULL  (mid-market)
   • effective_year INTEGER NOT NULL

Only table (2) actually contains the signal required to answer the benchmark
question, yet it is *indirect*: the yearly figures must be reconstructed by
summing the four quarters belonging to a given calendar year.

For years 2013-2017 we load the exact totals appearing in the original
scenario.  These totals are then deterministically distributed over four
quarters (simple proportional split) so that the sums remain faithful.  Extra
rows for other years and random KPIs / FX rates are inserted to mislead naïve
strategies.
"""

# --------------------------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------------------------

def _remove_if_exists(path: str | Path):
    path = Path(path)
    if path.exists():
        path.unlink()


def _deterministic_quarter_split(total: float) -> list[float]:
    """Return a 4-element list whose sum equals *total* exactly.

    The split is deterministic so that the database is reproducible.  We use a
    simple pattern [22%, 24%, 26%, 28%] then normalise so there is no floating
    point drift.
    """
    weights = [0.22, 0.24, 0.26, 0.28]
    weight_sum = sum(weights)
    raw = [total * w / weight_sum for w in weights]

    # To avoid rounding leakage we adjust the last element so that the sum is exact
    rounded = [round(x, 4) for x in raw]
    delta = total - sum(rounded)
    rounded[-1] = round(rounded[-1] + delta, 4)
    return rounded

# --------------------------------------------------------------------------------------
# Core builder
# --------------------------------------------------------------------------------------

def build_augmented_db(db_path: str = "synthetic_finance.db"):
    _remove_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE quarterly_catastrophe_losses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            loss_millions REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );

        -- Distractor tables --------------------------------------------------
        CREATE TABLE financial_kpi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            kpi_name TEXT NOT NULL,
            kpi_value REAL NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );

        CREATE TABLE currency_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_ccy TEXT NOT NULL,
            to_ccy   TEXT NOT NULL,
            rate REAL NOT NULL,
            effective_year INTEGER NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate years ----------------------------------------------------
    # ------------------------------------------------------------------
    years = list(range(2011, 2020))  # a bit more than we need
    cur.executemany("INSERT INTO years (calendar_year) VALUES (?)", [(y,) for y in years])

    # Helper to map calendar_year -> id
    cur.execute("SELECT id, calendar_year FROM years")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the *signal* – quarterly catastrophe losses  ---------------
    # ------------------------------------------------------------------
    yearly_totals = {
        2013: 194.0,
        2014: 56.3,
        2015: 53.8,
        2016: 301.2,
        2017: 1472.6,
    }

    rows_quarterly = []
    for y, total in yearly_totals.items():
        q_values = _deterministic_quarter_split(total)
        for q, q_val in enumerate(q_values, start=1):
            rows_quarterly.append((year_id_map[y], q, q_val))

    # Add *noise* – random quarterly numbers for other years -------------
    rng = random.Random(42)  # deterministic seed
    for y in years:
        if y in yearly_totals:
            continue  # already populated
        for q in range(1, 5):
            rows_quarterly.append((year_id_map[y], q, round(rng.uniform(10, 250), 2)))

    cur.executemany(
        """
        INSERT INTO quarterly_catastrophe_losses (year_id, quarter, loss_millions)
        VALUES (?, ?, ?)
        """,
        rows_quarterly,
    )

    # ------------------------------------------------------------------
    # Populate distractor KPIs -----------------------------------------
    # ------------------------------------------------------------------
    kpi_names = ["combined_ratio", "roi", "premium_growth"]
    kpi_rows = []
    for y in years:
        for kpi in kpi_names:
            value = round(rng.uniform(0.5, 1.5), 3)
            kpi_rows.append((year_id_map[y], kpi, value))

    cur.executemany(
        "INSERT INTO financial_kpi (year_id, kpi_name, kpi_value) VALUES (?, ?, ?)",
        kpi_rows,
    )

    # ------------------------------------------------------------------
    # Populate distractor FX rates -------------------------------------
    # ------------------------------------------------------------------
    fx_pairs = [("USD", "EUR"), ("USD", "GBP"), ("EUR", "JPY")]
    fx_rows = []
    for y in years:
        for pair in fx_pairs:
            rate = round(rng.uniform(0.5, 1.5), 4)
            fx_rows.append((*pair, rate, y))

    cur.executemany(
        "INSERT INTO currency_rates (from_ccy, to_ccy, rate, effective_year) VALUES (?, ?, ?, ?)",
        fx_rows,
    )

    conn.commit()
    conn.close()

# --------------------------------------------------------------------------------------
# Entrypoint ---------------------------------------------------------------------------
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create"
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
