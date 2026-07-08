import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer, more distractive SQLite database for the Duke-Realty scenario.
The core information required to answer the question (impairment adjustment
amounts for 2001 and 2002) is still present but is now buried inside a more
elaborate schema with additional, irrelevant data to increase reasoning depth.

Schema overview
===============
1. companies
   - company_id  INTEGER  PRIMARY KEY
   - name        TEXT     UNIQUE

2. metrics
   - metric_code TEXT     PRIMARY KEY            (e.g. "IA" for impairment adj.)
   - name        TEXT                            (human-readable)
   - category    TEXT                            (e.g. "non-cash", "expense" …)

3. financial_reports  (one per company per year)
   - report_id   INTEGER  PRIMARY KEY
   - company_id  INTEGER  REFERENCES companies(company_id)
   - year        INTEGER
   - report_type TEXT     (e.g. "10-K")

4. metric_values
   - report_id   INTEGER  REFERENCES financial_reports(report_id)
   - metric_code TEXT     REFERENCES metrics(metric_code)
   - raw_value   TEXT      -- value exactly as would be seen in a PDF (may contain
                             $, commas, parentheses for negatives, etc.)
   - absolute_value REAL   -- numeric magnitude (positive) for simpler math
   - unit        TEXT      -- e.g. "USD_thousands"
   - PRIMARY KEY (report_id, metric_code)

The impairment adjustment numbers we care about live in metric_values, but many
other irrelevant rows and even additional companies are also inserted.
"""

# ---------------------------------------------------------------------------
# Helpers for schema creation & population
# ---------------------------------------------------------------------------

COMPANY_NAME = "Duke Realty Corporation"

# Metric codes (subset)
METRICS = [
    ("IA", "impairment_adjustment", "non_cash"),
    ("GOS_DP", "gain_on_sales_depreciable_props", "income"),
    ("GOS_LAND", "gain_on_land_sales", "income"),
    ("RENT_REV", "rental_revenue", "revenue"),
    ("INT_EXP", "interest_expense", "expense"),
]

YEARS = [1999, 2000, 2001, 2002, 2003]

# True values needed for the answer (absolute magnitudes)
TRUE_IMPAIRMENT_VALUES = {
    2001: 4800.0,
    2002: 9379.0,
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_code TEXT PRIMARY KEY,
            name        TEXT,
            category    TEXT
        );

        CREATE TABLE IF NOT EXISTS financial_reports (
            report_id   INTEGER PRIMARY KEY,
            company_id  INTEGER REFERENCES companies(company_id),
            year        INTEGER,
            report_type TEXT
        );

        CREATE TABLE IF NOT EXISTS metric_values (
            report_id      INTEGER REFERENCES financial_reports(report_id),
            metric_code    TEXT    REFERENCES metrics(metric_code),
            raw_value      TEXT,
            absolute_value REAL,
            unit           TEXT,
            PRIMARY KEY (report_id, metric_code)
        );
        """
    )
    conn.commit()


def insert_companies(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (COMPANY_NAME,))
    conn.commit()


def insert_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO metrics(metric_code, name, category) VALUES (?, ?, ?);",
        METRICS,
    )
    conn.commit()


def random_dollar_str(value: float, negative_chance: float = 0.3) -> str:
    """Return a string like "$ -12,345 ( 12,345 )" or "$ 12,345" etc."""
    is_negative = random.random() < negative_chance
    val = int(round(value))
    if is_negative:
        return f"$ -{val:,} ( {val:,} )"
    else:
        return f"$ {val:,}"


def insert_reports_and_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Get company_id for Duke Realty
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (COMPANY_NAME,))
    company_id = cur.fetchone()[0]

    for yr in YEARS:
        # Insert a report row
        cur.execute(
            "INSERT INTO financial_reports(company_id, year, report_type) VALUES (?, ?, ?);",
            (company_id, yr, "10-K"),
        )
        report_id = cur.lastrowid

        for code, metric_name, _ in METRICS:
            # Determine value
            if code == "IA" and yr in TRUE_IMPAIRMENT_VALUES:
                abs_val = TRUE_IMPAIRMENT_VALUES[yr]
            else:
                # generate distractor random numbers
                abs_val = random.uniform(1000, 50000)

            raw_val = random_dollar_str(abs_val)
            cur.execute(
                """
                INSERT INTO metric_values(report_id, metric_code, raw_value, absolute_value, unit)
                VALUES (?, ?, ?, ?, ?);
                """,
                (report_id, code, raw_val, abs_val, "USD_thousands"),
            )
    conn.commit()


# Insert an additional, irrelevant company with lots of noisy data to increase DB size.
OTHER_COMPANIES = [
    "Acme Holdings", "Global Widget Inc.", "Pinnacle Partners", "Foobar Enterprises"
]


def insert_noisy_companies(conn: sqlite3.Connection):
    cur = conn.cursor()
    for name in OTHER_COMPANIES:
        cur.execute("INSERT INTO companies(name) VALUES (?);", (name,))
        other_id = cur.lastrowid
        # Create reports for 1999-2003 with completely random numbers
        for yr in YEARS:
            cur.execute(
                "INSERT INTO financial_reports(company_id, year, report_type) VALUES (?, ?, ?);",
                (other_id, yr, "10-K"),
            )
            rpt_id = cur.lastrowid
            for code, _, _ in METRICS:
                val = random.uniform(500, 70000)
                raw = random_dollar_str(val)
                cur.execute(
                    "INSERT INTO metric_values(report_id, metric_code, raw_value, absolute_value, unit) VALUES (?, ?, ?, ?, ?);",
                    (rpt_id, code, raw, val, "USD_thousands"),
                )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        insert_companies(conn)
        insert_metrics(conn)
        insert_reports_and_metrics(conn)
        insert_noisy_companies(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Make randomness reproducible for testing purposes
    random.seed(42)

    generate_augmented_db(args.output)
