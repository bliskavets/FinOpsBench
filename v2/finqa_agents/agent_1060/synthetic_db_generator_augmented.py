import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a *richer* SQLite database than the minimal one created in
step 2.  The goal is to introduce additional entities/relations so that an
agent must navigate a less-obvious path to obtain the numbers needed for the
question «What would 2007 free cash flow have been without capital spending, in
millions?».

Schema (high-level)
===================
• financial_year(id, year, note)
• metric(id, code, description)
• metric_value(id, year_id  → financial_year.id, metric_id → metric.id, value)
    – Holds headline figures such as *free_cash_flow* (already aggregated).

• capex_breakdown(id, year_id, segment, spending)
    – Stores capital spending by segment.  The *total* cap-ex for a given year
      is obtained by summing rows in this table (spending is negative).

Additional noise / decoy tables (not needed to answer the question):
• exchange_rates, loan_agreements, pension_payments

Although only a handful of rows are essential, many irrelevant rows are
inserted to make the environment less trivial.
"""

###############################################################################
# Data definitions – small handcrafted core + a few noisy extras
###############################################################################

YEARS: List[Tuple[int, str]] = [
    (2005, "Year preceding the refinancing."),
    (2006, "Transitional year post-refinancing."),
    (2007, "Target year for the question."),
    (2008, "Management outlook year (forecast)."),
]

# Headline metrics we care about (stored already aggregated)
METRIC_ROWS: List[Tuple[int, str, float]] = [
    # year, metric_code, value (millions)
    (2005, "free_cash_flow", 267.1),
    (2006, "free_cash_flow", 183.1),
    (2007, "free_cash_flow", 440.4),
    (2005, "cash_from_ops", 558.8),
    (2006, "cash_from_ops", 401.4),
    (2007, "cash_from_ops", 673.0),
]

# Capital-spending breakdown – the number of rows per year is >1 so that an
# agent must aggregate to recover the total (-308.5 for 2007).
CAPEX_ROWS: List[Tuple[int, str, float]] = [
    # year, segment, spending (negative number = cash outflow)
    (2005, "growth_projects",  -180.0),
    (2005, "maintenance",      -111.7),

    (2006, "growth_projects",  -150.0),
    (2006, "maintenance",      -129.6),

    (2007, "growth_projects",  -180.0),  # mentioned «~$180 million on growth»
    (2007, "maintenance",      -128.5),  # remainder to tie to total ‑308.5

    # 2008 plan – irrelevant to the answer
    (2008, "growth_projects",  -200.0),
    (2008, "maintenance",      -150.0),
]

# Noise / decoy tables --------------------------------------------------------
EXCHANGE_RATE_ROWS: List[Tuple[int, str, float]] = [
    (2007, "EUR/USD", 1.38),
    (2006, "EUR/USD", 1.26),
]

LOAN_ROWS: List[Tuple[int, str, float]] = [
    (2007, "multi-currency revolver", 705.0),
    (2007, "short-term uncommitted", 345.0),
]

PENSION_ROWS: List[Tuple[int, float]] = [
    (2007, 27.3),
    (2006, 20.0),
]

###############################################################################
# Helper to map natural keys (year, metric_code) → surrogate IDs
###############################################################################

def build_mappings(cur) -> Tuple[Dict[int, int], Dict[str, int]]:
    """After inserting into financial_year and metric, retrieve the mappings
    so we can populate the fact tables with foreign keys."""
    cur.execute("SELECT id, year FROM financial_year")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, code FROM metric")
    metric_map = {row[1]: row[0] for row in cur.fetchall()}
    return year_map, metric_map

###############################################################################
# Main routine to build the DB
###############################################################################

def build_database(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    # Drop old objects if they exist for idempotency
    for tbl in [
        "pension_payments",
        "loan_agreements",
        "exchange_rates",
        "capex_breakdown",
        "metric_value",
        "metric",
        "financial_year",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")

    # Core dimension tables ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_year (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER UNIQUE NOT NULL,
            note  TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metric (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_value (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value      REAL    NOT NULL,
            FOREIGN KEY(year_id)   REFERENCES financial_year(id),
            FOREIGN KEY(metric_id) REFERENCES metric(id)
        )
        """
    )

    # Transaction-level cap-ex details ---------------------------------------
    cur.execute(
        """
        CREATE TABLE capex_breakdown (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id  INTEGER NOT NULL,
            segment  TEXT    NOT NULL,
            spending REAL    NOT NULL,
            FOREIGN KEY(year_id) REFERENCES financial_year(id)
        )
        """
    )

    # Decoy tables ------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE exchange_rates (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            pair    TEXT    NOT NULL,
            rate    REAL    NOT NULL,
            FOREIGN KEY(year_id) REFERENCES financial_year(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE loan_agreements (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            facility TEXT   NOT NULL,
            amount   REAL   NOT NULL,
            FOREIGN KEY(year_id) REFERENCES financial_year(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE pension_payments (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            payment REAL    NOT NULL,
            FOREIGN KEY(year_id) REFERENCES financial_year(id)
        )
        """
    )

    # Populate dimension tables ----------------------------------------------
    cur.executemany(
        "INSERT INTO financial_year(year, note) VALUES (?, ?)",
        YEARS,
    )

    # Distinct metric codes from METRIC_ROWS
    metric_codes = sorted({row[1] for row in METRIC_ROWS})
    cur.executemany(
        "INSERT INTO metric(code, description) VALUES (?, ?)",
        [(code, f"Metric for {code.replace('_', ' ')}") for code in metric_codes],
    )

    # Get mappings to use as foreign keys
    year_map, metric_map = build_mappings(cur)

    # Populate metric_value ---------------------------------------------------
    cur.executemany(
        "INSERT INTO metric_value(year_id, metric_id, value) VALUES (?, ?, ?)",
        [
            (year_map[year], metric_map[metric], value)
            for (year, metric, value) in METRIC_ROWS
        ],
    )

    # Populate capex_breakdown ------------------------------------------------
    cur.executemany(
        "INSERT INTO capex_breakdown(year_id, segment, spending) VALUES (?, ?, ?)",
        [
            (year_map[year], segment, spending)
            for (year, segment, spending) in CAPEX_ROWS
        ],
    )

    # Insert noise tables -----------------------------------------------------
    cur.executemany(
        "INSERT INTO exchange_rates(year_id, pair, rate) VALUES (?, ?, ?)",
        [(year_map[year], pair, rate) for (year, pair, rate) in EXCHANGE_RATE_ROWS],
    )

    cur.executemany(
        "INSERT INTO loan_agreements(year_id, facility, amount) VALUES (?, ?, ?)",
        [(year_map[year], facility, amount) for (year, facility, amount) in LOAN_ROWS],
    )

    cur.executemany(
        "INSERT INTO pension_payments(year_id, payment) VALUES (?, ?)",
        [(year_map[year], payment) for (year, payment) in PENSION_ROWS],
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic_finance.db with richer structure.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite database to create.")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
