import argparse
import os
import random
import sqlite3
from datetime import date

"""Augmented synthetic database generator for the PNC liquidity scenario.
This version creates a noticeably richer schema that forces an agent to perform
multiple hops before it can obtain the numbers that matter for the question.

Schema overview (only the tables that matter for the answer are described – a
few purely distracting tables are created as well to increase the surface
area):

1. financial_reports
   -------------------------------------------------
   report_id        INTEGER PRIMARY KEY
   year             INTEGER            – fiscal year the report belongs to
   period           TEXT               – e.g. "FY", "Q1", "Q2", "Q3", "Q4", "12-31"
   issued_date      TEXT               – ISO date when the report was filed

2. balance_sheet_items
   -------------------------------------------------
   report_id        INTEGER  – FK → financial_reports.report_id
   item_name        TEXT     – e.g. "Cash and cash equivalents"
   value_billion    REAL

3. item_categories  – maps each balance-sheet item into a *high-level* category
   -------------------------------------------------
   item_name        TEXT PRIMARY KEY
   category         TEXT  – e.g. "Liquid Asset", "Non-Liquid Asset"

4. debt_issues – each individual debt line that appears in a report
   -------------------------------------------------
   report_id        INTEGER  – FK → financial_reports.report_id
   debt_type        TEXT     – "Senior", "Subordinated", "Covered Bond", …
   value_billion    REAL

5. ***Distractor*** tables (never used by the correct plan but useful to confuse)
   a. macro_scenarios
   b. fx_rates_history
   c. executive_compensation

Only a single record in this fairly large schema is actually required for the
answer.  The relevant path is:

  financial_reports → balance_sheet_items → item_categories  (liquid assets)
  financial_reports → debt_issues                           (senior + subordinated debt)

The generator below inserts rows for years 2015-2019 to make searching harder
and sprinkles in a handful of unrelated rows.
"""

LIQUID_ASSET_COMPONENTS = [
    "Cash and cash equivalents",
    "Federal funds sold",
    "Resale agreements",
    "Trading securities",
    "Interest-earning deposits with banks",
]

NON_LIQUID_COMPONENTS = [
    "Goodwill",
    "Mortgage servicing rights",
    "Premises and equipment",
    "Deferred tax assets",
]

DEBT_TYPES_RELEVANT = ["Senior", "Subordinated"]

OTHER_DEBT_TYPES = ["FHLB Advances", "Covered Bond", "Mortgage backed notes"]

# Key figures for the *correct* answer year (2017)
TOTAL_LIQUID_ASSETS_2017 = 90.6  # in billions USD (sum of components inserted)
TOTAL_DEBT_2017 = 33.3           # senior + subordinated as of 2017-12-31


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS financial_reports (
            report_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            period       TEXT NOT NULL,
            issued_date  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS balance_sheet_items (
            report_id        INTEGER NOT NULL,
            item_name        TEXT NOT NULL,
            value_billion    REAL NOT NULL,
            FOREIGN KEY (report_id) REFERENCES financial_reports(report_id)
        );

        CREATE TABLE IF NOT EXISTS item_categories (
            item_name TEXT PRIMARY KEY,
            category  TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS debt_issues (
            report_id     INTEGER NOT NULL,
            debt_type     TEXT NOT NULL,
            value_billion REAL NOT NULL,
            FOREIGN KEY (report_id) REFERENCES financial_reports(report_id)
        );

        /* Distractor tables */
        CREATE TABLE IF NOT EXISTS macro_scenarios (
            scenario_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS fx_rates_history (
            ccy        TEXT,
            rate_to_usd REAL,
            as_of_date TEXT
        );

        CREATE TABLE IF NOT EXISTS executive_compensation (
            exec_id INTEGER,
            name    TEXT,
            total_comp REAL,
            year INTEGER
        );
        """
    )

    conn.commit()


def insert_item_categories(conn: sqlite3.Connection):
    cur = conn.cursor()
    rows = [(item, "Liquid Asset") for item in LIQUID_ASSET_COMPONENTS] + [
        (item, "Non-Liquid Asset") for item in NON_LIQUID_COMPONENTS
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO item_categories(item_name, category) VALUES(?, ?);",
        rows,
    )
    conn.commit()


def create_report(conn: sqlite3.Connection, year: int, period: str) -> int:
    """Return report_id (insert if necessary)."""
    cur = conn.cursor()
    cur.execute(
        """SELECT report_id FROM financial_reports WHERE year = ? AND period = ?""",
        (year, period),
    )
    row = cur.fetchone()
    if row:
        return row[0]

    issued = date(year, 3, 1).isoformat() if period == "FY" else date(year, 12, 31).isoformat()
    cur.execute(
        """INSERT INTO financial_reports(year, period, issued_date)
            VALUES(?, ?, ?);""",
        (year, period, issued),
    )
    conn.commit()
    return cur.lastrowid


def distribute_total_into_components(total: float, n: int) -> list[float]:
    """Utility to split a total amount into `n` random parts that sum to total."""
    # Generate n-1 random break points in (0, total) and sort them.
    cuts = sorted(random.uniform(0, total) for _ in range(n - 1))
    pieces = [cuts[0]] + [cuts[i + 1] - cuts[i] for i in range(n - 2)] + [total - cuts[-1]]
    return pieces


def populate_year(conn: sqlite3.Connection, year: int):
    """Populate BOTH liquid assets and debt for a given year, mostly distractors."""

    # --- Create FY report (period = "FY")
    fy_report_id = create_report(conn, year, "FY")

    # Distribute a pseudo-random total liquid asset amount (if year == 2017 use known value)
    total_liq = TOTAL_LIQUID_ASSETS_2017 if year == 2017 else random.uniform(60, 110)
    parts = distribute_total_into_components(total_liq, len(LIQUID_ASSET_COMPONENTS))

    cur = conn.cursor()
    for item_name, value in zip(LIQUID_ASSET_COMPONENTS, parts):
        cur.execute(
            "INSERT INTO balance_sheet_items(report_id, item_name, value_billion) VALUES(?, ?, ?);",
            (fy_report_id, item_name, round(value, 2)),
        )

    # Add some non-liquid items (distractors)
    for nl_item in NON_LIQUID_COMPONENTS:
        cur.execute(
            "INSERT INTO balance_sheet_items(report_id, item_name, value_billion) VALUES(?, ?, ?);",
            (fy_report_id, nl_item, round(random.uniform(1, 20), 2)),
        )

    # Debt – add a separate period report for 12-31 so agents must map years→periods
    eoy_report_id = create_report(conn, year, "12-31")

    # Relevant debt lines
    if year == 2017:
        # keep debt ratio exact: senior + subordinated = 33.3 (split randomly)
        split = random.uniform(10, 23)
        debt_rows = [
            (eoy_report_id, "Senior", round(split, 2)),
            (eoy_report_id, "Subordinated", round(33.3 - split, 2)),
        ]
    else:
        # Generate distractors for other years
        senior = random.uniform(25, 40)
        subordinated = random.uniform(2, 15)
        debt_rows = [
            (eoy_report_id, "Senior", round(senior, 2)),
            (eoy_report_id, "Subordinated", round(subordinated, 2)),
        ]

    # Add other, irrelevant debt lines
    for other_type in OTHER_DEBT_TYPES:
        debt_rows.append(
            (eoy_report_id, other_type, round(random.uniform(1, 15), 2))
        )

    cur.executemany(
        "INSERT INTO debt_issues(report_id, debt_type, value_billion) VALUES(?, ?, ?);",
        debt_rows,
    )

    conn.commit()


def populate_distractor_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Insert a few rows into macro_scenarios and fx_rates_history purely as noise
    macro_rows = [
        ("Stress_Adverse", "Severe global recession leads to credit contraction"),
        ("Baseline", "Steady growth with mild inflation"),
    ]
    cur.executemany(
        "INSERT INTO macro_scenarios(name, description) VALUES(?, ?);", macro_rows
    )
    fx_rows = [
        ("EUR", 1.12, "2017-12-31"),
        ("GBP", 1.34, "2017-12-31"),
        ("JPY", 0.0091, "2017-12-31"),
    ]
    cur.executemany(
        "INSERT INTO fx_rates_history(ccy, rate_to_usd, as_of_date) VALUES(?,?,?);",
        fx_rows,
    )
    # Exec comp
    exec_rows = [
        (1, "CEO", 15.2, 2017),
        (2, "CFO", 7.8, 2017),
    ]
    cur.executemany(
        "INSERT INTO executive_compensation(exec_id, name, total_comp, year) VALUES(?,?,?,?);",
        exec_rows,
    )
    conn.commit()


def populate_all(conn: sqlite3.Connection):
    insert_item_categories(conn)
    for yr in range(2015, 2020):
        populate_year(conn, yr)
    populate_distractor_tables(conn)


def main():
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance database with distractors"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    # Make sure we start fresh every time
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_all(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
