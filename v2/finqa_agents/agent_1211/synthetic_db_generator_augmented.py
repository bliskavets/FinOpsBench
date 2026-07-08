import argparse
import sqlite3
import random

"""
Augmented synthetic database generator for the stock–compensation scenario.

To make the environment more challenging we split the original single-table
representation into three inter-related tables and sprinkle in a considerable
amount of additional – but ultimately irrelevant – data.  The path to obtain the
numbers necessary to answer the question therefore becomes longer and noisier,
while still being fully deterministic and reproducible.

Schema
======
metric_definitions
    id          INTEGER  PRIMARY KEY AUTOINCREMENT
    name        TEXT     UNIQUE NOT NULL   -- e.g. "tax_benefit"
    category    TEXT                     -- grouping / distraction

fiscal_years
    id          INTEGER  PRIMARY KEY AUTOINCREMENT
    year        INTEGER  UNIQUE NOT NULL
    notes       TEXT                     -- unused fluff

metric_year_values
    id            INTEGER  PRIMARY KEY AUTOINCREMENT
    metric_id     INTEGER  NOT NULL      -- FK → metric_definitions(id)
    fiscal_year   INTEGER  NOT NULL      -- FK → fiscal_years(id)
    value         REAL     NOT NULL      -- figure in millions
    source        TEXT                  -- pretend provenance metadata

Indexes / FKs are added purely for realism – tools will query through them.
"""

TAX_BENEFIT_DATA = {
    2009: 68,
    2008: 82,
    2007: 64,
}

# A selection of distraction metrics with arbitrary (fake) values
DISTRACTION_METRICS = {
    "rsus": {2009: 124, 2008: 132, 2007: 109},
    "performance_plans": {2009: 60, 2008: 67, 2007: 54},
    "stock_options": {2009: 21, 2008: 24, 2007: 22},
    "employee_stock_purchase_plans": {2009: 4, 2008: 3, 2007: 3},
    # Extend with a couple of totally irrelevant metrics spanning more years
    "executive_bonus_pool": {2010: 45, 2011: 48, 2012: 50},
    "net_promoter_score": {2010: 37, 2011: 42, 2012: 39},
}

CATEGORIES = {
    "tax_benefit": "taxation",
    "rsus": "equity_comp",
    "performance_plans": "equity_comp",
    "stock_options": "equity_comp",
    "employee_stock_purchase_plans": "equity_comp",
    "executive_bonus_pool": "cash_comp",
    "net_promoter_score": "misc_kpi",
}

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE metric_definitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT
        );

        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            notes TEXT
        );

        CREATE TABLE metric_year_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value REAL NOT NULL,
            source TEXT,
            FOREIGN KEY(metric_id) REFERENCES metric_definitions(id),
            FOREIGN KEY(fiscal_year) REFERENCES fiscal_years(id)
        );

        CREATE INDEX idx_metric_year ON metric_year_values(metric_id, fiscal_year);
        """
    )
    conn.commit()


def insert_metric_definitions(conn: sqlite3.Connection):
    cur = conn.cursor()
    for metric_name, category in CATEGORIES.items():
        cur.execute(
            "INSERT INTO metric_definitions(name, category) VALUES(?, ?);",
            (metric_name, category),
        )
    conn.commit()


def insert_fiscal_years(conn: sqlite3.Connection):
    """Insert years 2007-2012 inclusive so that irrelevant extra years exist."""
    cur = conn.cursor()
    for year in range(2007, 2013):
        # Add a nonsense note about economic context to make rows heavier.
        note = f"Year {year}: macro-note {random.choice(['bull', 'bear', 'flat'])} market."
        cur.execute("INSERT INTO fiscal_years(year, notes) VALUES(?, ?);", (year, note))
    conn.commit()


def lookup_metric_id(conn, metric_name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM metric_definitions WHERE name = ?;", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Metric '{metric_name}' missing from metric_definitions.")
    return row[0]


def insert_metric_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to pull fiscal_year PK from the fiscal_years table
    def fy_id(year: int) -> int:
        cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
        return cur.fetchone()[0]

    # Insert tax_benefit first (the target metric)
    tax_metric_id = lookup_metric_id(conn, "tax_benefit")
    for yr, val in TAX_BENEFIT_DATA.items():
        cur.execute(
            "INSERT INTO metric_year_values(metric_id, fiscal_year, value, source) "
            "VALUES(?, ?, ?, ?);",
            (tax_metric_id, fy_id(yr), val, "10-K table"),
        )

    # Insert distractions
    for metric_name, year_values in DISTRACTION_METRICS.items():
        m_id = lookup_metric_id(conn, metric_name)
        for yr, val in year_values.items():
            # Add pseudo-random tiny noise on value to simulate measurement error
            noisy_val = round(val + random.uniform(-0.4, 0.4), 2)
            cur.execute(
                "INSERT INTO metric_year_values(metric_id, fiscal_year, value, source) "
                "VALUES(?, ?, ?, ?);",
                (m_id, fy_id(yr), noisy_val, "internal DB"),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to save the SQLite database.")
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_metric_definitions(conn)
        insert_fiscal_years(conn)
        insert_metric_values(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
