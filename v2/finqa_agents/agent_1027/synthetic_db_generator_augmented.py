import argparse
import os
import sqlite3
from datetime import datetime
from random import randint, uniform, choice, seed

# ---------------------------------------------------------------------------
# Synthetic (augmented) database generator for the MSR fair-value scenario
# ---------------------------------------------------------------------------
# The aim of this "augmented" generator is to make the underlying data model
# notably richer than the minimal schema required to answer the question.  We
# purposefully introduce additional tables and many more rows (including
# plausible but ultimately irrelevant financial metrics) so that tool-calling
# agents have a longer reasoning path – and more potential distractions – on
# the way to finding the correct answer.
# ---------------------------------------------------------------------------

seed(42)  # For reproducibility of the pseudo-random noise data

###############################################################################
# Helpers
###############################################################################

def _create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or overwrite) a SQLite database file and return the connection."""
    if os.path.exists(db_path):
        os.remove(db_path)  # start from a clean slate every run
    return sqlite3.connect(db_path)


def _exec(conn: sqlite3.Connection, sql: str, params: tuple | None = None):
    cur = conn.cursor()
    cur.execute(sql, params or ())
    conn.commit()

###############################################################################
# Schema definition
###############################################################################

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Quarterly MSR fair values (this is the authoritative source we will
    #    later rely on to obtain the year-end figures for 2010 & 2011).
    cur.execute(
        """
        CREATE TABLE msr_fair_values_quarterly (
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            fair_value_millions REAL NOT NULL,
            PRIMARY KEY (year, quarter)
        );
        """
    )

    # 2) Hedging instruments linked to MSRs – included purely as distractors.
    cur.execute(
        """
        CREATE TABLE msr_hedge_positions (
            hedge_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            derivative_type TEXT,
            notionals_millions REAL,
            pnl_millions REAL
        );
        """
    )

    # 3) Interest-rate curves (irrelevant for the final answer but realistic).
    cur.execute(
        """
        CREATE TABLE interest_rate_curves (
            curve_date TEXT,
            tenor_years INTEGER,
            rate_percent REAL,
            PRIMARY KEY (curve_date, tenor_years)
        );
        """
    )

    # 4) Generic economic indicators (another distractor table).
    cur.execute(
        """
        CREATE TABLE economic_indicators (
            indicator_date TEXT PRIMARY KEY,
            gdp_growth REAL,
            unemployment_rate REAL,
            inflation_rate REAL
        );
        """
    )

    conn.commit()

###############################################################################
# Data population helpers
###############################################################################

def _populate_quarterly_msr(conn: sqlite3.Connection):
    """Insert quarterly MSR fair-value rows for multiple years."""
    cur = conn.cursor()

    # Authoritative figures (Q4 – year-end) that matter for the question.
    key_values = {
        2010: {4: 1033},
        2011: {4: 647},
    }

    # For variety, add Q1-Q3 numbers plus a handful of extra years (noise).
    years = [2008, 2009, 2010, 2011, 2012, 2013]
    for yr in years:
        for q in range(1, 5):
            if yr in key_values and q in key_values[yr]:
                fv = key_values[yr][q]
            else:
                # Generate plausible but arbitrary values that will *not* be
                # used in the official answer.
                base = 600 if yr >= 2011 else 1000
                jitter = uniform(-50, 50)
                fv = max(100, base + jitter + (q * uniform(-5, 5)))
            cur.execute(
                "INSERT INTO msr_fair_values_quarterly (year, quarter, fair_value_millions) VALUES (?,?,?);",
                (yr, q, round(fv, 2)),
            )
    conn.commit()


def _populate_hedges(conn: sqlite3.Connection):
    cur = conn.cursor()
    derivatives = ["swap", "option", "future", "forward", "swaption"]
    for yr in range(2008, 2014):
        for _ in range(randint(3, 8)):
            cur.execute(
                "INSERT INTO msr_hedge_positions (year, derivative_type, notionals_millions, pnl_millions) VALUES (?,?,?,?);",
                (
                    yr,
                    choice(derivatives),
                    round(uniform(50, 500), 2),
                    round(uniform(-20, 20), 2),
                ),
            )
    conn.commit()


def _populate_rates(conn: sqlite3.Connection):
    cur = conn.cursor()
    dates = [f"{y}-12-31" for y in range(2008, 2014)]
    for d in dates:
        for tenor in (1, 2, 3, 5, 7, 10, 30):
            cur.execute(
                "INSERT INTO interest_rate_curves (curve_date, tenor_years, rate_percent) VALUES (?,?,?);",
                (d, tenor, round(uniform(0.5, 6.0), 3)),
            )
    conn.commit()


def _populate_macro(conn: sqlite3.Connection):
    cur = conn.cursor()
    dates = [f"{y}-12-31" for y in range(2008, 2014)]
    for d in dates:
        cur.execute(
            "INSERT INTO economic_indicators (indicator_date, gdp_growth, unemployment_rate, inflation_rate) VALUES (?,?,?,?);",
            (
                d,
                round(uniform(-4.0, 5.0), 2),
                round(uniform(3.0, 10.0), 2),
                round(uniform(0.0, 4.0), 2),
            ),
        )
    conn.commit()

###############################################################################
# Main entry point
###############################################################################

def generate_augmented_db(db_path: str):
    conn = _create_connection(db_path)
    try:
        _create_schema(conn)
        _populate_quarterly_msr(conn)
        _populate_hedges(conn)
        _populate_rates(conn)
        _populate_macro(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the MSR scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    start = datetime.utcnow()
    generate_augmented_db(args.output)
    duration = (datetime.utcnow() - start).total_seconds()
    print(f"Augmented synthetic database generated at {args.output} (took {duration:.2f}s)")


if __name__ == "__main__":
    main()
