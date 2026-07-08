import argparse
import os
import sqlite3
import random
import datetime as _dt
from typing import List, Tuple

"""
This *augmented* database generator intentionally builds a considerably more
complex schema than the minimal version.  It introduces a small constellation
of tables that mirrors how a real-world corporate data-warehouse might store
annual financial metrics as well as many *distractor* entities that are **not**
required to answer the task, thereby increasing the search space for an agent.

Schema overview (only the essential columns shown):

1. fiscal_periods
       id INTEGER PK
       year INTEGER  -- e.g. 2017
       period_end_date TEXT  -- ISO date, always 31-12-YYYY for simplicity

2. metric_definitions
       metric_name TEXT PK        -- canonical identifier, e.g. "net_provision_interest_penalties"
       human_readable_name TEXT   -- nice display name
       unit TEXT                  -- e.g. "million_usd"
       description TEXT           -- long form description (noise for the agent)

3. financial_metrics
       id INTEGER PK
       fiscal_period_id INTEGER FK → fiscal_periods(id)
       metric_name TEXT FK → metric_definitions(metric_name)
       metric_value REAL          -- numeric value

4. tax_audit_cases  (pure distraction)
       id INTEGER PK
       jurisdiction TEXT
       open_date TEXT
       status TEXT
       potential_exposure_musd REAL

5. exchange_rates  (pure distraction)
       id INTEGER PK
       date TEXT
       currency TEXT
       usd_rate REAL

Only *net_provision_interest_penalties* for the fiscal years 2015-2017 are
needed, but we additionally sprinkle other metrics and years (noise) so that
an agent cannot simply grab the first three rows that look relevant.
"""

DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------

ESSENTIAL_PROVISIONS: List[Tuple[int, float]] = [
    (2015, 20.0),
    (2016, 34.0),
    (2017, 38.0),
]

OTHER_YEARS = [2012, 2013, 2014, 2018, 2019]
OTHER_METRICS = [
    ("operating_income", "Operating Income", "million_usd"),
    ("ebitda", "EBITDA", "million_usd"),
    ("net_interest_expense", "Net Interest Expense", "million_usd"),
    ("total_assets", "Total Assets", "million_usd"),
]

# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def create_database(db_path: str = DB_PATH_DEFAULT):
    # Ensure repeatability by clearing any existing file first
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. fiscal_periods
    cur.execute(
        """
        CREATE TABLE fiscal_periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE,
            period_end_date TEXT NOT NULL
        );
        """
    )

    # Insert all years (essential + noise)
    all_years = sorted({y for y, _ in ESSENTIAL_PROVISIONS}.union(OTHER_YEARS))
    cur.executemany(
        "INSERT INTO fiscal_periods (year, period_end_date) VALUES (?, ?);",
        [(y, f"{y}-12-31") for y in all_years],
    )

    # 2. metric_definitions
    cur.execute(
        """
        CREATE TABLE metric_definitions (
            metric_name TEXT PRIMARY KEY,
            human_readable_name TEXT,
            unit TEXT,
            description TEXT
        );
        """
    )

    # Register the key metric first
    cur.execute(
        """
        INSERT INTO metric_definitions (metric_name, human_readable_name, unit, description)
        VALUES (?,?,?,?);
        """,
        (
            "net_provision_interest_penalties",
            "Net provision for interest and penalties",
            "million_usd",
            "Annual net provision that the company recognised for income-tax related interest and penalty charges.",
        ),
    )

    # Register other (distractor) metrics
    cur.executemany(
        "INSERT INTO metric_definitions (metric_name, human_readable_name, unit, description) VALUES (?,?,?,?);",
        [m + (f"Randomly generated {m[1].lower()} metric.",) for m in OTHER_METRICS],
    )

    # 3. financial_metrics
    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_period_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            FOREIGN KEY (fiscal_period_id) REFERENCES fiscal_periods(id),
            FOREIGN KEY (metric_name) REFERENCES metric_definitions(metric_name)
        );
        """
    )

    # Helper: map year → fiscal_period_id
    cur.execute("SELECT year, id FROM fiscal_periods;")
    year_to_id = {row[0]: row[1] for row in cur.fetchall()}

    # Insert essential net-provision metrics
    cur.executemany(
        "INSERT INTO financial_metrics (fiscal_period_id, metric_name, metric_value) VALUES (?,?,?);",
        [
            (year_to_id[year], "net_provision_interest_penalties", value)
            for year, value in ESSENTIAL_PROVISIONS
        ],
    )

    # Insert distractor net-provision numbers *for other years* (values picked randomly)
    random.seed(42)
    cur.executemany(
        "INSERT INTO financial_metrics (fiscal_period_id, metric_name, metric_value) VALUES (?,?,?);",
        [
            (year_to_id[y], "net_provision_interest_penalties", random.uniform(10, 60))
            for y in OTHER_YEARS
        ],
    )

    # Insert other metric types for *all* years to create table bloat
    other_metric_rows = []
    for year in all_years:
        for metric_name, _, _ in OTHER_METRICS:
            value = random.uniform(100, 5000)
            other_metric_rows.append((year_to_id[year], metric_name, value))
    cur.executemany(
        "INSERT INTO financial_metrics (fiscal_period_id, metric_name, metric_value) VALUES (?,?,?);",
        other_metric_rows,
    )

    # 4. tax_audit_cases (pure distraction)
    cur.execute(
        """
        CREATE TABLE tax_audit_cases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jurisdiction TEXT,
            open_date TEXT,
            status TEXT,
            potential_exposure_musd REAL
        );
        """
    )
    dummy_cases = [
        ("US", "2018-01-31", "open", 2300.0),
        ("Germany", "2019-06-15", "closed", 15.5),
        ("Brazil", "2017-03-20", "open", 120.0),
    ]
    cur.executemany(
        "INSERT INTO tax_audit_cases (jurisdiction, open_date, status, potential_exposure_musd) VALUES (?,?,?,?);",
        dummy_cases,
    )

    # 5. exchange_rates (pure distraction, 90 random rows)
    cur.execute(
        """
        CREATE TABLE exchange_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            currency TEXT,
            usd_rate REAL
        );
        """
    )
    currencies = ["EUR", "GBP", "JPY", "BRL", "AUD", "CHF"]
    start = _dt.date(2015, 1, 1)
    daterows = []
    for i in range(90):
        day = start + _dt.timedelta(days=i)
        currency = random.choice(currencies)
        rate = round(random.uniform(0.5, 5), 4)
        daterows.append((day.isoformat(), currency, rate))
    cur.executemany(
        "INSERT INTO exchange_rates (date, currency, usd_rate) VALUES (?,?,?);",
        daterows,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Entry-point wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DB_PATH_DEFAULT,
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
