import argparse
import sqlite3
from datetime import datetime

"""
Synthetic Database Generator – Augmented Version
------------------------------------------------
In the *basic* environment the answer could be obtained by reading the total
AOCI balance that was stored directly in a single table.  To make the reasoning
path longer – and the environment therefore harder – the augmented version no
longer stores the aggregate balance explicitly.  Instead, every reporting date
stores *component*-level balances and the agent must aggregate them to obtain
the required totals.

The schema now consists of three tables:
    1. component_codes            – Lookup table (code ➜ human description)
    2. report_dates               – All reporting dates that appear in the data
    3. aoci_component_balances    – Balance **per (date, component)**

The *totals* for a date are the sum of all component balances for that date.
The data inserted here have been chosen so that the **sum** for each year end
matches the values used in the basic environment:
    • 27-Dec-2014 ➜   666  (in millions USD)
    • 26-Dec-2015 ➜    60
    • 31-Dec-2016 ➜   106   (distractor year, not required for the task)

Although 2016 is not needed to answer the question, it adds additional rows and
components that may distract a poorly-designed agent.
"""

COMPONENTS = {
    "AFS": "Unrealised holding gains / (losses) on available-for-sale investments",
    "DTA": "Deferred tax asset valuation allowance",
    "DER": "Unrealised holding gains / (losses) on derivatives",
    "PSC": "Prior service credits / (costs)",
    "ACT": "Actuarial gains / (losses)",
    "FX":  "Foreign currency translation adjustment",
}

# (report_date ISO, {component_code: balance})
RAW_BALANCES = [
    (
        "2014-12-27",
        {
            "AFS": 2459,
            "DTA": 26,
            "DER": -423,
            "PSC": -47,
            "ACT": -1004,
            "FX":  -345,
        },
    ),
    (
        "2015-12-26",
        {
            "AFS": 1749,
            "DTA": 8,
            "DER": -266,
            "PSC": -40,
            "ACT": -876,
            "FX":  -515,
        },
    ),
    # Distractor year
    (
        "2016-12-31",
        {
            "AFS": 2164,
            "DTA": 0,
            "DER": -259,
            "PSC": -40,
            "ACT": -1240,
            "FX":  -519,
        },
    ),
]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Component lookup
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS component_codes (
            component_code TEXT PRIMARY KEY,
            description    TEXT NOT NULL
        );
        """
    )

    # 2. Reporting dates
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS report_dates (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date  TEXT UNIQUE NOT NULL,  -- ISO YYYY-MM-DD
            fiscal_year  INTEGER NOT NULL,
            fiscal_qtr   TEXT               -- e.g., 'Q4', left NULL for simplicity
        );
        """
    )

    # 3. Component-level balances
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aoci_component_balances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date_id  INTEGER NOT NULL,
            component_code  TEXT NOT NULL,
            balance         INTEGER NOT NULL,   -- in millions USD, can be negative
            FOREIGN KEY (report_date_id) REFERENCES report_dates(id),
            FOREIGN KEY (component_code) REFERENCES component_codes(component_code)
        );
        """
    )

    conn.commit()


def populate_reference_data(conn: sqlite3.Connection):
    """Insert rows into component_codes and report_dates tables."""
    cur = conn.cursor()

    # Component lookup
    cur.executemany(
        "INSERT OR IGNORE INTO component_codes (component_code, description) VALUES (?, ?);",
        COMPONENTS.items(),
    )

    # Reporting dates
    report_date_rows = [
        (rd, datetime.strptime(rd, "%Y-%m-%d").year, None)
        for rd, _ in RAW_BALANCES
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO report_dates (report_date, fiscal_year, fiscal_qtr) VALUES (?, ?, ?);",
        report_date_rows,
    )

    conn.commit()


def populate_component_balances(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Build mapping report_date -> id for FK insertion
    cur.execute("SELECT id, report_date FROM report_dates;")
    date_id_map = {row[1]: row[0] for row in cur.fetchall()}

    rows_to_insert = []
    for rd, component_dict in RAW_BALANCES:
        rd_id = date_id_map[rd]
        for comp_code, balance in component_dict.items():
            rows_to_insert.append((rd_id, comp_code, balance))

    cur.executemany(
        "INSERT INTO aoci_component_balances (report_date_id, component_code, balance) VALUES (?, ?, ?);",
        rows_to_insert,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Create (or overwrite) the SQLite database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_data(conn)
        populate_component_balances(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
