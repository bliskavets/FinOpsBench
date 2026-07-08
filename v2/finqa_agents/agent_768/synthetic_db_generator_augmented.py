import argparse
import os
import sqlite3
from typing import List, Tuple

"""Synthetic (augmented) finance DB generator
------------------------------------------------
Compared with the simple version, this generator
creates a richer schema that spreads the relevant
information (EPS and share counts) across multiple
normalized tables while also adding decoy data to
increase task complexity.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or recreate) the SQLite database at `db_path`."""
    if os.path.exists(db_path):
        os.remove(db_path)  # ensure deterministic clean state
    return sqlite3.connect(db_path)


def exec_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


# ---------------------------------------------------------------------------
# Schema definition
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
-- Companies master table (allows future multi-company support)
CREATE TABLE companies (
    company_id   INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    ticker       TEXT
);

-- Earnings per share, split by type (basic / diluted)
CREATE TABLE eps (
    company_id   INTEGER NOT NULL,
    fiscal_year  INTEGER NOT NULL,
    eps_type     TEXT    NOT NULL,     -- 'basic' | 'diluted'
    eps_value    REAL    NOT NULL,     -- dollars per share
    PRIMARY KEY (company_id, fiscal_year, eps_type),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Share counts (in millions), split by type (basic / diluted)
CREATE TABLE share_counts (
    company_id    INTEGER NOT NULL,
    fiscal_year   INTEGER NOT NULL,
    share_type    TEXT    NOT NULL,    -- 'basic' | 'diluted'
    share_count   REAL    NOT NULL,    -- millions of shares
    PRIMARY KEY (company_id, fiscal_year, share_type),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Other financial metrics (mostly decoy rows to mislead naive strategies)
CREATE TABLE financial_results (
    company_id   INTEGER NOT NULL,
    fiscal_year  INTEGER NOT NULL,
    metric_name  TEXT    NOT NULL,     -- e.g., 'net_income', 'total_revenue'
    value        REAL    NOT NULL,     -- unit depends on metric (we will state millions)
    PRIMARY KEY (company_id, fiscal_year, metric_name),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);

-- Market conditions (irrelevant for this question, purely for noise)
CREATE TABLE market_conditions (
    fiscal_year  INTEGER PRIMARY KEY,
    sp500_return REAL,     -- annual S&P 500 % return
    vix_avg      REAL      -- average VIX level
);
"""

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def insert_company(conn: sqlite3.Connection):
    conn.execute(
        "INSERT INTO companies (company_id, name, ticker) VALUES (1, 'The Hartford Financial Services Group', 'HIG');"
    )


def generate_eps_data() -> List[Tuple[int, int, str, float]]:
    """Return list of rows for `eps` table (company_id, year, type, value)."""
    data = []
    # Values from the disclosure (years 2006-2008)
    disclosure = {
        2006: {"basic": 8.89, "diluted": 8.69},
        2007: {"basic": 9.32, "diluted": 9.24},
        2008: {"basic": -8.99, "diluted": -8.99},
    }
    # Add some extra surrounding years with plausible but irrelevant numbers
    extra = {
        2005: {"basic": 7.56, "diluted": 7.42},
        2009: {"basic": 1.15, "diluted": 1.12},
        2010: {"basic": 2.73, "diluted": 2.68},
    }
    disclosure.update(extra)

    for year, types in disclosure.items():
        for eps_type, value in types.items():
            data.append((1, year, eps_type, value))
    return data


def generate_share_count_data() -> List[Tuple[int, int, str, float]]:
    data = []
    disclosure = {
        2006: {"basic": 308.8, "diluted": 315.9},
        2007: {"basic": 316.3, "diluted": 319.1},
        2008: {"basic": 306.7, "diluted": 306.7},
    }
    extra = {
        2005: {"basic": 300.4, "diluted": 303.1},
        2009: {"basic": 310.2, "diluted": 312.8},
        2010: {"basic": 315.0, "diluted": 317.4},
    }
    disclosure.update(extra)

    for year, types in disclosure.items():
        for share_type, count in types.items():
            data.append((1, year, share_type, count))
    return data


def generate_financial_results_data() -> List[Tuple[int, int, str, float]]:
    """Insert decoy net income and other metrics. Purposefully omit 2007 net income."""
    results = []
    # A few decoy net income values (millions)
    decoy_net_income = {
        2005: 2265.3,
        2006: 2748.0,  # (roughly 8.89*308.8) real but not used directly
        2008: -2757.3,
        2009: 357.6,
    }
    for year, value in decoy_net_income.items():
        results.append((1, year, "net_income", value))

    # Add another metric, e.g., total revenue (completely distracting)
    total_rev = {
        2006: 21456.7,
        2007: 22573.9,
        2008: 19642.1,
        2009: 20318.4,
    }
    for year, value in total_rev.items():
        results.append((1, year, "total_revenue", value))
    return results


def generate_market_conditions_data() -> List[Tuple[int, float, float]]:
    return [
        (2005, 3.0, 12.2),
        (2006, 13.6, 12.8),
        (2007, 3.5, 17.5),
        (2008, -38.5, 32.7),
        (2009, 23.5, 24.5),
        (2010, 12.8, 22.5),
    ]


# ---------------------------------------------------------------------------
# Population routine
# ---------------------------------------------------------------------------

def populate_data(conn: sqlite3.Connection):
    insert_company(conn)

    # Populate EPS table
    eps_rows = generate_eps_data()
    conn.executemany(
        "INSERT INTO eps (company_id, fiscal_year, eps_type, eps_value) VALUES (?,?,?,?);",
        eps_rows,
    )

    # Populate share counts table
    share_rows = generate_share_count_data()
    conn.executemany(
        "INSERT INTO share_counts (company_id, fiscal_year, share_type, share_count) VALUES (?,?,?,?);",
        share_rows,
    )

    # Populate financial results
    fin_rows = generate_financial_results_data()
    conn.executemany(
        "INSERT INTO financial_results (company_id, fiscal_year, metric_name, value) VALUES (?,?,?,?);",
        fin_rows,
    )

    # Populate market conditions (noise table)
    market_rows = generate_market_conditions_data()
    conn.executemany(
        "INSERT INTO market_conditions (fiscal_year, sp500_return, vix_avg) VALUES (?,?,?);",
        market_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Main CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        exec_script(conn, SCHEMA_SQL)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
