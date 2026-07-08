import argparse
import random
import sqlite3
from pathlib import Path

"""Augmented synthetic database generator.

We deliberately split the information that is necessary to compute the 2007
pre-tax aggregate net unrealised loss across several related tables and add a
substantial amount of distracting data that is *not* required for the final
answer.  This forces an agent to

1. locate the reporting period (via the year ➜ period_id mapping),
2. fetch the AFTER-TAX unrealised loss for that period from the `unrealised_losses`
   table,
3. fetch the associated tax impact from the `tax_impacts` table, and finally
4. add the two figures together.

The same pattern exists for multiple metric codes so that the agent can easily
be led astray unless it selects the correct code (``UNREALIZED_LOSS``).

All currency figures are stored in *millions of USD*.
"""

# Default file name used by the harness
DEFAULT_DB_PATH = Path("synthetic_finance.db")

# ----------------------------------------------------------------------------
# Helpers for synthetic noise -------------------------------------------------
# ----------------------------------------------------------------------------

OTHER_METRIC_CODES = [
    "FX_GAIN", "DERIVATIVE_ASSET", "CREDIT_LOSS", "RESTRUCTURING_EXPENSE",
    "WRITE_OFF", "UNREALIZED_GAIN", "PENSION_COST"
]


def generate_noise_rows(years):
    """Generate random numeric rows for a list of years and a list of metric codes
    that are *not* relevant to the task.
    """
    noise = []
    for yr in years:
        period_id = yr  # In this simple set-up period_id is equal to the year.
        for code in OTHER_METRIC_CODES:
            amt = round(random.uniform(1.0, 50.0), 1)
            noise.append((period_id, code, False, amt))
    return noise


# ----------------------------------------------------------------------------
# Schema creation -------------------------------------------------------------
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_periods (
            period_id INTEGER PRIMARY KEY,  -- surrogate key, we simply use the fiscal year
            fiscal_year INTEGER NOT NULL UNIQUE,
            filing_type TEXT DEFAULT '10-K'
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS unrealised_losses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER,
            metric_code TEXT,               -- e.g., 'UNREALIZED_LOSS'
            after_tax_flag BOOLEAN,         -- 1 = after-tax figure, 0 = pre-tax or other
            amount_million REAL,
            FOREIGN KEY (period_id) REFERENCES reporting_periods(period_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_impacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER,
            metric_code TEXT,
            tax_effect_million REAL,
            description TEXT,
            FOREIGN KEY (period_id) REFERENCES reporting_periods(period_id)
        );
        """
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Data population -------------------------------------------------------------
# ----------------------------------------------------------------------------

def populate_core_data(conn: sqlite3.Connection):
    """Insert the *essential* rows that are needed to answer the question."""
    cur = conn.cursor()

    # 1. Reporting periods (we only add 2006-2009 to have some distraction)
    core_years = [2006, 2007, 2008, 2009]
    cur.executemany(
        "INSERT OR IGNORE INTO reporting_periods (period_id, fiscal_year) VALUES (?, ?);",
        [(yr, yr) for yr in core_years],
    )

    # 2. Unrealised losses AFTER TAX for 2007 & 2008 – the figures required
    unrealised_rows = [
        # period_id, metric_code, after_tax_flag, amount_million
        (2007, "UNREALIZED_LOSS", True, 3.2),   # after-tax loss 2007
        (2008, "UNREALIZED_LOSS", True, 15.8),  # after-tax loss 2008
    ]

    # 3. Tax impacts associated with the above metric
    tax_rows = [
        (2007, "UNREALIZED_LOSS", 2.0, "Income-tax provision related to unrealised loss"),
        (2008, "UNREALIZED_LOSS", 10.2, "Income-tax provision related to unrealised loss"),
    ]

    cur.executemany(
        """
        INSERT INTO unrealised_losses (period_id, metric_code, after_tax_flag, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        unrealised_rows,
    )

    cur.executemany(
        """
        INSERT INTO tax_impacts (period_id, metric_code, tax_effect_million, description)
        VALUES (?, ?, ?, ?);
        """,
        tax_rows,
    )

    conn.commit()


def populate_noise_data(conn: sqlite3.Connection):
    """Insert a large number of irrelevant rows to increase task complexity."""
    cur = conn.cursor()

    # Generate noisy unrealised_losses rows for various *other* metric codes & years
    noise_rows = generate_noise_rows([2006, 2007, 2008, 2009, 2010])
    cur.executemany(
        """
        INSERT INTO unrealised_losses (period_id, metric_code, after_tax_flag, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        noise_rows,
    )

    # Tax impacts for those noise metrics
    tax_noise = []
    for prd, code, _, _ in noise_rows:
        tax_noise.append((prd, code, round(random.uniform(0.1, 5.0), 1), "Noise tax figure"))

    cur.executemany(
        """
        INSERT INTO tax_impacts (period_id, metric_code, tax_effect_million, description)
        VALUES (?, ?, ?, ?);
        """,
        tax_noise,
    )

    conn.commit()


# ----------------------------------------------------------------------------
# Entry point -----------------------------------------------------------------
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="SQLite file to generate (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Always (re)create the DB from scratch for deterministic behaviour
    if Path(args.output).exists():
        Path(args.output).unlink()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_noise_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
